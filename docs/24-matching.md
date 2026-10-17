# 24 — Recompilation à l'identique à grande échelle (phase 6, chantier US1)

_2026-10-16. Tâches T002 à T005 de `specs/005-matching-analysis/tasks.md` (US1, SC-001)._

Une fonction est **recompilée à l'identique** quand une source C++ écrite pour ce dépôt, compilée
par `mwshc` 2.4, donne exactement les octets de l'image : code, literal pool et remplissage. Seuls
les mots couverts par une relocation peuvent différer. Depuis cette phase, une relocation dont la
cible est connue est **vérifiée** au lieu d'être masquée (`@sym`, voir plus bas). La méthode, le
format des fichiers et les contre-épreuves sont ceux de [14-proofs](14-proofs.md). Ce document
décrit leur extension à l'échelle, les recettes de correspondance, les écarts restés ouverts et
les symboles que ces preuves contredisent.

## Résultat

```text
$ tools/run_proofs.sh | tail -4
---
files: 29  as expected: 29  failed: 0  errors: 0
byte-identical functions: recompiled 771, runtime library 44; counter-proofs failing as expected: 10
relocations of the passing proofs: 2488 of 2567 checked against the image (@sym), the rest masked
```

| | Avant (fin de phase 5) | Après |
|---|---|---|
| Fonctions du jeu recompilées | 22 | **771** |
| … dont sources écrites à la main | 22 | 225 (+203) |
| … dont destructeurs générés (`dtors.cpp`) | 0 | 546 |
| Octets du code du jeu recompilés | 1 630 (0,09 %) | **32 970 (1,87 %)** |
| … sources écrites à la main | 1 630 (0,09 %) | 5 670 (0,32 %) |
| Contre-épreuves | 4 | **10** (+6) |
| Relocations vérifiées | 0 | 2 488 sur 2 567 |
| Fonctions du runtime (`MSLRuntimeDC.LIB`, sans recompilation) | 44 | 44 |

Le code du jeu compte 13 301 fonctions, soit 1 763 432 octets (tailles de
`symbols/functions.csv`). Les mesures viennent de `python3 tools/coverage.py --no-append`
(colonnes `matched` et `matched_bytes_pct`) et de `tools/run_proofs.sh`.

L'objectif SC-001 est atteint par les seules sources écrites à la main : 203 nouvelles fonctions,
pour 100 demandées, et 6 nouvelles contre-épreuves, pour 3 demandées. Les 546 destructeurs
générés sont comptés à part. Ils testent systématiquement `symbols/class-hierarchy.csv`, mais
leur source est mécanique (voir « Destructeurs générés »).

## Méthode

1. **Classement des candidates** (`tools/match_candidates.py`, T002). Le script retient les
   fonctions du jeu : texte `game_text` ou `sinit_text` de `memory-map.csv`, sans correspondance
   SDK (`sdk-matches.csv`) et hors des plages runtime et tierces de `source-layout.csv`. Il les
   décode sur la baserom (`tools/sh4feat.py`), puis les trie par score croissant :
   `taille + 24·flottants + 16·appels non nommés + 6·branches + 12·appels virtuels
   − 32·(classe ayant un layout) − 16·(nom connu)`. La sortie `build/match-candidates.csv` est
   dérivée et déterministe. Ses colonnes sont `address, size, extent, name, source, cls, layout,
   fpu, calls, named_calls, vcalls, branches, empty, proved, score`. On a écarté les 735
   fonctions vides (`rts ; nop`) et la plupart des `return 0/1` de 4 octets : elles gonfleraient
   le compte sans rien prouver.
2. **Écriture** : pour chaque candidate, le désassemblage (`sh-elf-objdump` sur la baserom) et le
   C de Ghidra (`build/decomp`) servent de modèle. La source est écrite à la main dans un fichier
   par famille de classes. Aucune source de pso-gc ni du projet PAL n'est recopiée. Les noms de
   classes, de champs et de fonctions sont ceux de `symbols/`, et les noms inconnus restent
   `f_XXXX`, `vtXXXXXXXX` ou `FUN_xxx`.
3. **Comparaison** : `python3 tools/mw_compare.py --diff FICHIER` affiche côte à côte les
   désassemblages des fonctions qui diffèrent. On itère sur l'écriture, puis on consigne la
   recette qui a fait correspondre la fonction (section suivante).
4. **Hypothèses** : chaque fichier commence par `@hypothesis` et `@confirms`.
   `symbols/proofs.csv` reçoit une ligne par hypothèse confirmée. Pour les fonctions, c'est la
   ligne `functions.csv` (corps et bornes). S'y ajoutent les lignes `class-fields.csv` (types et
   signes), `signatures.csv` (handlers 6x), `globals.csv`, `method-names.csv` et
   `function-names.csv` dont la cible est vérifiée, et `class-hierarchy.csv` pour les
   destructeurs.

### Fichiers de preuve ajoutés

| Fichier | Fonctions | Contenu |
|---|---|---|
| `tobjplayer.cpp` | 4 | accesseurs et initialisations de `TObjPlayer` |
| `items.cpp` | 29 | `TItemEquipBase`, `TItemObject`, modèles de tir, armes `TItemWpn*` |
| `tail_calls.cpp` | 17 | enveloppes à appel terminal (`jmp`) dont la cible est vérifiée |
| `entities.cpp` | 13 | sous-classes de `vt8C26C7FC` (`game_flags`, `pos_x`) |
| `enemies.cpp` | 31 | ennemis, PNJ (`snd_play_se`), bosses du type 4 |
| `map_objects.cpp` | 29 | objets de carte (pièges, clés, capteurs, saisons) |
| `misc_small.cpp` | 21 | petites structures, constructeurs, enveloppes libres |
| `controls.cpp` | 17 | `run_task` et `render` de contrôles, fenêtres, séquences, démos |
| `rain.cpp` | 2 | `TObjRain::update` et `draw_line` : boucles et flottants (128 et 132 octets) |
| `floats.cpp` | 24 | constantes, arguments et retours flottants, appel virtuel du slot 24 |
| `player_o2.cpp` | 12 | handlers 6x en **-O2** (prédicat matérialisé, voir plus bas) |
| `alt_heap_objects.cpp` | 4 | classes libérées dans `alt_heap` |
| `dtors.cpp` | 546 | destructeurs générés (`--emit-dtors`) |
| `include/tobject.h`, `include/entity.h` | — | déclarations partagées : `TObject` (0x20 octets), `vt8C26C7FC` (`game_flags`, `pos_x/y/z`) |

### Contre-épreuves ajoutées

| Fichier | Changement unique | Effet |
|---|---|---|
| `xfail_u16_minus1.cpp` | champ `unsigned short` = 0xFFFF au lieu de `short` = -1 | littéral `mov.l` au lieu de `mov #-1` (4 fonctions) |
| `xfail_unsigned_counters.cpp` | `f_04EC` en `unsigned long`, compteur de `TObjRain` en `long` | `tst`/`movt` au lieu de `cmp/ge` ; `cmp/gt` au lieu de `cmp/hi` (3 fonctions) |
| `xfail_definition_order.cpp` | appelée définie avant son appelant | mwshc l'inline (1 fonction) |
| `xfail_short_promotion.cpp` | paramètre ou temporaire `short` au lieu d'`int` | `exts.w` absent (2 fonctions) |
| `xfail_reloc_targets.cpp` | code identique, cibles changées (callee, destructeur parent, globales) | refusé par la vérification `@sym` ; un simple masquage l'aurait accepté (3 fonctions) |
| `xfail_predicate_o4.cpp` | `player_o2.cpp` compilé en `-O4` | prédicat matérialisé supprimé (10 fonctions) |

## Outillage

- **`#include "include/x.h"`** : `mw_compare.py` copie `tests/mwshc/include/` à côté de la
  source, dans le répertoire temporaire. mwshc ne voit donc que des chemins relatifs, car un
  chemin Linux absolu serait pris pour une option ([11](11-mwshc-verification.md)).
- **`// @sym ADDR nom`** : on le place dans la source ou dans un en-tête inclus, même
  indirectement. Il donne l'adresse d'un symbole externe. Pour chaque relocation `R_SH_DIR32`
  vers ce symbole, `mw_compare.py` vérifie que le mot de l'image vaut `ADDR + addend`. Les
  fonctions étiquetées `@addr` dans le même fichier sont des cibles connues d'office. Le nom
  s'écrit de trois façons : le nom ELF exact (`__vt__12TObjNpcARW00`), un nom C ou global
  (`obj_heap`, `memset`), ou `Classe::méthode`, qui couvre le mangling Metrowerks
  `méthode__<n>Classe…` (`TObject::__dt`, `THeap::heap_free`). Une cible fausse compte comme un
  écart (`xfail_reloc_targets.cpp`). La ligne de résultat donne `k/n relocs checked`.
  `run_proofs.sh` en fait le total.
- **`tools/match_candidates.py --emit-dtors FICHIER [--dtor-max-size N] [--skip A,B]`** :
  génère `dtors.cpp` (section suivante).
- **`tools/coverage.py`** : deux colonnes en fin de ligne, `matched` et `matched_bytes_pct`.
  - *Calcul* : on prend les étiquettes `@addr` distinctes des fichiers de preuve, sauf les
    contre-épreuves (`@expect-fail`) et les comparaisons de bibliothèque (`@library`), et on les
    restreint aux fonctions du jeu définies par `match_candidates.game_functions()`. Le
    pourcentage rapporte la somme de leurs tailles (`functions.csv`) à la taille totale du code
    du jeu.
  - *Pas de mwshc* : le calcul n'en a pas besoin, car `tools/rebuild.sh` s'arrête si une preuve
    échoue. Si `build/logs/00-proofs.log` existe, un fichier qu'il marque FAILED, ERROR ou
    UNEXPECTED n'est pas compté.
  - *Historique* : `symbols/coverage-history.csv` a un en-tête plus ancien. Il est réécrit une
    fois, avec les deux colonnes en fin et des cellules vides pour les lignes passées (option
    `--history=CHEMIN` pour tester sur une copie). Cette réécriture n'a pas encore été faite :
    ce chantier n'a utilisé que `--no-append`.

## Destructeurs générés

Pour une classe dérivée de `TObject` qui n'a ni code propre ni membre à détruire, le destructeur
Metrowerks fait toujours la même chose :

1. si `this` est non nul, il écrit le vptr de la classe ;
2. il appelle le destructeur du parent avec `r5 = 0` ;
3. si le drapeau `short` reçu en `r5` est > 0, il appelle `operator delete`, ici
   `obj_heap->heap_free(this)`, inline et hérité de `TObject` ;
4. il rend `this`.

`--emit-dtors` retient ces classes dans `class-hierarchy.csv`. Il faut un destructeur de 50
octets au plus et une chaîne de parents qui mène à `TObject`. Le script déclare chaque classe
avec son parent (`class C : public P { virtual ~C(); };`) et définit un destructeur vide. Les
déclarations vont des parents vers les enfants, les définitions des enfants vers les parents :
un destructeur parent défini avant son appelant serait inliné.

Sur 549 destructeurs essayés, 546 correspondent avec leurs quatre relocations vérifiées : vtable
de la classe, destructeur du parent, `obj_heap`, `heap_free`.

- **Ce que ces preuves établissent** : l'arête parent et l'adresse de la vtable de chaque classe,
  l'absence de code utilisateur dans ces destructeurs, et le tas de libération. Ce n'est pas une
  vérification indépendante de l'arête, car `class_hierarchy.py` l'a lue dans ce même
  destructeur. C'est sa confirmation à l'octet.
- **Les trois écarts** : `vt8C2711FC`, `vt8C271218` et `vt8C271250` libèrent par `alt_heap`
  (8C4EA2E4). Ils sont écrits à la main dans `alt_heap_objects.cpp`, avec leur parent
  `vt8C271234`, dont le destructeur remet aussi à zéro son `u32 +0x24`.
- **Noms en double** : trois noms sont portés par plusieurs vtables (voir « Contradictions »).
  Ces classes reçoivent le nom `vtXXXXXXXX`, une classe C++ par vtable.

Pour régénérer après une évolution de la hiérarchie :

```bash
python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp --skip 8C0A9FDC,8C0AB0B8,8C0ABC4C
tools/run_proofs.sh tests/mwshc/dtors.cpp
```

## Recettes de correspondance (mwshc 2.4, SH-4)

> Synthèse par thème de toutes les recettes : [45-codegen-patterns](45-codegen-patterns.md). Cette section reste la trace chronologique de la phase 6.

Les recettes de [14](14-proofs.md) restent valables : signé et non signé, appel virtuel, `delete`,
constructeur, `&= ~1`, index, inlining, ordre des lectures, `-bool on`. Ce chantier en ajoute :

**Types et constantes**
- **`short` = -1** : un `short` qui reçoit -1 donne `mov #-1`. Un `unsigned short` qui reçoit
  0xFFFF donne un littéral 0x0000FFFF (`mov.l`). C'est un test de signe pour les champs 16 bits
  (`xfail_u16_minus1.cpp`).
- **Rendre un `short`** : `mov.w` sans `extu.w`. Un `unsigned short` ajoute `extu.w`. Le type
  de retour se lit donc dans le code.
- **Promotion explicite** : un `s16` passé à un paramètre `int` ou `long`, ou rangé dans un
  temporaire `int`, est relu par `mov.w` puis étendu par un `exts.w` explicite. Avec un
  paramètre ou un temporaire `short`, il n'y a pas d'`exts.w` (`xfail_short_promotion.cpp`).
  Le `exts.w` révèle donc la largeur du paramètre de l'appelée.
- **Index converti** : un index `int` comparé tel quel mais converti en `short` à l'accès
  (`b[(short)i]`) donne un `exts.w` avant le seul accès. C'est le cas de 8C252B78.

**Accès mémoire**
- **Déplacements au-delà de +0x3C** : `mov.l @(disp,Rn)` s'arrête à +0x3C pour un mot et à +0x1E
  pour un demi-mot. Au-delà, l'adresse se calcule par `mov r4,r0 ; add #imm,r0` si l'immédiat
  tient sur 8 bits signés (+0x64, +0x20 pour un `u16`), sinon par un littéral et `@(r0,Rn)`. Rien
  à écrire : mwshc choisit seul.
- **Affectation de structure** : copier une structure de trois `float` (`Vec3 a = b`) donne trois
  paires `mov.l` sans FPU. Écrire `a.x = b.x` donnerait des `fmov`. Un bloc `mov.l` entre deux
  champs flottants signale donc une affectation de structure.
- **Sous-objet** : `owner->v.z` replie `0x754 + 8` en un littéral 0x75C. Pour retrouver
  `add #0x754` puis `add #8`, il faut passer par un pointeur temporaire (`Vec3 *v = &owner->v;
  v->z = …`) ou par un accesseur inline (8C17A478).
- **Pointeur qui avance** : `Pair *q = p; for (…; q++)` donne `add #8,r4`, alors que `p[i]`
  donne `shll2 ; shll` (8C25EA04).
- **Ordre des écritures** : l'ordre des affectations du source est conservé, celui des
  chargements de littéraux non. Ainsi, pour `m_name = …; m_size = sizeof(T);`, mwshc charge le
  nom puis la taille, comme dans le jeu.

**Appels et arguments**
- **Appel terminal** : une fonction dont la dernière instruction est un appel sans valeur
  utilisée devient `mov.l cible,r0 ; jmp @r0`. C'est vrai de `-O2` à `-O4`, et aussi pour une
  méthode qui appelle `Parent::méthode()`.
- **Ordre d'évaluation des arguments** : de droite à gauche. Pour `f(0, 1.0f)`, mwshc émet
  `fldi1 fr4` avant `mov #0,r5`, alors que `f(1.0f, 0)` donne l'inverse. Les flottants vont dans
  fr4, fr5… et les entiers dans r4… indépendamment. L'ordre des instructions donne donc l'ordre
  des paramètres.
- **Retour flottant** : `fldi0 fr0` avant `rts`. Les slots 26 des conteneurs et des pièges
  rendent un `float` 0.0, pas un entier.
- **Constantes flottantes** : 0.0 et 1.0 viennent de `fldi0` et `fldi1`, les autres d'un littéral
  lu par `mova` puis `fmov`.

**Contrôle et inlining**
- **Booléen dans le délai de `rts`** : `return x >= 0 ? 1 : 0;` place `movt` dans le délai de
  `rts`. `return x >= 0;` le place avant (8C03C0B8).
- **Définition avant appel = inlining** : c'est vrai aussi d'une méthode de structure et d'un
  destructeur parent. Pour reproduire un appel, il faut définir l'appelée après son appelant
  (`xfail_definition_order.cpp`). C'est l'ordre de l'image, où l'appelée suit souvent son
  appelant (8C0DB27C puis 8C0DB294).
- **Destructeurs** : `C::~C() {}` suffit. Le vptr, l'appel du parent et `delete` sont générés.
  Un `operator delete` inline défini dans une classe s'applique à ses filles (`alt_heap`).

**Optimisation et idiomes**
- **Prédicat matérialisé** (`movt rN ; tst rN,rN ; bt`) : c'était un point ouvert depuis la
  phase 3. C'est le code de **`-O2`** pour une condition rangée dans une variable `int`, puis
  testée : `int remote = !is_local; if (remote) …`, `int ok = x >= 0; if (ok) …`,
  `int is3 = type == 3; if (is3) …`. En `-O3` ou `-O4`, la variable disparaît. Dans les mêmes
  handlers, l'index de `player_array` doit être écrit
  `*(T **)((char *)player_array + (id << 2))` : sinon `-O2` donne `mov #4 ; mul.l`. C'est la
  recette du projet PAL, retrouvée indépendamment ici.
- **Niveau d'optimisation par unité** : tous les fichiers en `@flags -O4` correspondent aussi
  en `-O3`. Aucune fonction ne sépare `-O3` de `-O4`. En `-O2`, sept fonctions échouent, en plus
  de `TObject::run_tasks` (`xfail_opt_level.cpp`) :
  - `TObjRain::update` et `draw_line` : en `-O3`, les adresses de base sont réduites en
    pointeurs ;
  - `TObjPlayer::v73` (8C02CC0C) ;
  - les deux `init` des Canadin (8C091508 et 8C09152C) ;
  - 8C252B78.

  À l'inverse, `player_o2.cpp` exige `-O2` (`xfail_predicate_o4.cpp`). Le niveau varie donc
  d'une unité de traduction à l'autre, ou d'un `#pragma` à l'autre. Les essais qui n'ont pas
  permis de trancher sont listés dans « Écarts ».

## Écarts non résolus et impasses

| Cible | Essais | Statut |
|---|---|---|
| `TObject::run_tasks` (8C0331E4) en `-O2` | masques `~1` et `~2` dans des variables locales (`unsigned long m1 = ~1`) | les constantes sont bien sorties de la boucle, mais l'allocation des registres et l'inlining de la récursion diffèrent ; l'unité 8C033xxx reste en `-O3` ou plus |
| `get_player_by_id` (8C021EF8) en `-O2` avec l'index par décalage | — | seuls l'ordre du literal pool et le délai du dernier `rts` diffèrent ; la preuve en `-O4` reste la référence |
| 8C104C68 (`mov.l @(r0,r4),r0 ; tst r0,r0 ; rts`) | `return f != 0`, `if (f) return 1`, `return !f`, `-bool on`, `-O0` à `-O4` | le `tst` sans usage visible reste inexpliqué ; T est peut-être rendu à l'appelant |
| `TObjPlayer::v73` (8C02CC0C) en `-O2` | — | correspond en `-O3` et `-O4` seulement ; l'unité de 8C02CC0C reste à dater |
| Destructeurs de plus de 50 octets (58, 62, 70… : membres à détruire, code propre) | non tentés | à écrire à la main, ou en étendant `--emit-dtors` aux membres |
| Fonctions `*_create` (`new T(…)` : 551, dont 161 de 56 octets) | non générées | la taille allouée et les arguments du constructeur ne se lisent que dans la fonction elle-même : une génération serait circulaire ; à écrire à la main par famille |
| 8C03B6F8 (envoi d'une 6x88 : structure sur la pile, prédicat) | non tenté | candidat suivant pour `player_o2.cpp` |
| 8C1380EC (« TTecSlicer_init », écrit les octets +0x1E et +0x1F) | non tenté | écrit dans `TObject.size` : ce n'est pas une méthode de `TTecSlicer` (voir « Contradictions ») |

## Contradictions avec les symboles existants

Les fichiers concernés appartiennent à d'autres chantiers. Ce chantier ne les a pas modifiés.
L'agent principal décide des corrections.

1. **`vt8C26C7FC.game_flags` (+0x34) est typé `f32`** dans `class-fields.csv` (« fmov.s »).
   Sept fonctions recompilées le lisent et l'écrivent comme un **champ de bits entier `u32`** :
   `mov.l`, `and` avec ~0x100, ~0x200 ou ~0x800, test `== 0x10`. Ce sont quatre fonctions
   d'`entities.cpp` et les trois bosses du type 4 d'`enemies.cpp`. Le type doit devenir `u32`, sauf union
   prouvée ailleurs.
2. **`vt8C26D23C.player_type` (+0x308) est un `s16`**, pas un `u16` : `exts.w` puis comparaison
   à 2 et à 3 (`player_o2.cpp`). Cela confirme l'indice de la phase 3.
3. **`TItemEquipBase.f_0140` est un `s16`** (rendu par `mov.w` sans `extu.w`).
   **`TItemWpnCSorcer.f_0238`** et **`TItemWpnPsychowand.f_0234`** sont des `s16` qui reçoivent -1.
   `class-fields.csv` les donne en `u16` « signe indéterminé ».
4. **`TObjEneMe1CanadinLeader.f_04EC` est un `s32`** (`f <= 0` par `cmp/ge`), pas un `u32`.
   `TObjEneDD.f_0390` est un `s32` comparé au `s16 phase` (+0x30A).
5. **`TItemProShieldModel_draw_model` (8C26092C) prend un `int`** en second paramètre (`exts.w`
   explicite chez l'appelant). `TItemProShieldModel.f_0142` est un `s16`.
6. **Noms de classe en double dans `class-hierarchy.csv`** :
   - `TObjContainerBase` : 8C26FC90 et 8C270240 ;
   - `TObjEneDf2Bringer_Eff_TpAbsorb1` : 8C274BC8, 8C274C18 et 8C274C34 ;
   - `TObjHexLine` : 8C28CD90 et 8C28CDAC.

   Une vtable correspond à une classe C++. Il faut au plus un nom par vtable, ou des noms
   distincts.
7. **Fonctions de petites structures rattachées à une classe d'objet par la propagation**
   (`propagation:ctor-init`, `name_functions.py`). Leur `this` n'est pas l'objet nommé :
   - 8C01E5C0 `TObjPlayer_init` construit une structure de trois mots mis à zéro ;
   - 8C03C3C8 `TObjPlayer_init_8C03C3C8` construit un tableau de 4 octets ;
   - 8C03C0B8 `TObjPlayer_update_8C03C0B8` décrémente le compteur `s32` en +4 d'une petite
     structure ;
   - 8C252B78 `TObjPlayer_init_8C252B78` met 19 octets à 0xFF en +0x48 ;
   - 8C25EA04 `TWindowSubComCard_init` met à zéro cinq paires de mots à partir de +0. Sur un
     `TObject`, ce serait `m_name` et `flags` ;
   - 8C0DB294 `TLockOnCursor_init_8C0DB294` initialise une structure {u16, u16, u32}, et
     8C0DB27C `TLockOnCursor_init` est le constructeur qui l'appelle ;
   - 8C1380EC `TTecSlicer_init_8C1380EC` écrit `TObject.size`.

   Ces noms désignent probablement des membres ou des sous-objets de ces classes. Le préfixe de
   classe est à revoir. Les preuves les déclarent comme structures anonymes (`Zero3`, `Bytes4`,
   `Countdown`…).
8. **Niveau d'optimisation** : [07-compiler](07-compiler.md), [11](11-mwshc-verification.md) et
   [14](14-proofs.md) disent « le code USA est compilé en -O3 ou plus ». C'est faux pour l'unité
   des handlers 6x 8C02Axxx–8C02Cxxx, compilée en `-O2` (12 fonctions,
   `xfail_predicate_o4.cpp`). La formulation juste est : « -O3 ou plus pour les unités de
   `TObject`, de `TObjRain` et de `get_player_by_id` (en l'état des sources essayées), -O2 pour
   celle des handlers 6x ».
9. **Hiérarchie apparente d'un nom de fonction** : 8C0911B8 `TObjEneMe1Canadin_v95` saute vers
   8C05B4C8 `TObjEneBm3FlyNest_v95`, mais `TObjEneMe1Canadin` ne descend pas de
   `TObjEneBm3FlyNest` (parents 8C26DB1C et 8C26DCDC). 8C05B4C8 est probablement une méthode
   d'un ancêtre commun mal préfixée. Ce n'est pas prouvé à l'octet : seule la cible du saut est
   lue.

## Commandes

```bash
python3 tools/match_candidates.py                       # build/match-candidates.csv
tools/run_proofs.sh                                     # toute la suite (≈ 2 s)
tools/run_proofs.sh tests/mwshc/enemies.cpp             # un fichier
python3 tools/mw_compare.py --diff tests/mwshc/floats.cpp        # désassemblages des écarts
python3 tools/mw_compare.py tests/mwshc/player_o2.cpp -O4        # changer de niveau
python3 tools/coverage.py --no-append                   # matched, matched_bytes_pct
python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp \
        --skip 8C0A9FDC,8C0AB0B8,8C0ABC4C               # régénérer les destructeurs
```

Il faut `wibo`, `mwshc.exe` (hors dépôt, [11](11-mwshc-verification.md)), `build/baserom.bin` et
`sh-elf-objdump` pour `--diff`. Le calcul de couverture n'a pas besoin de mwshc.

## Fichiers

| Fichier | Rôle |
|---|---|
| `tools/match_candidates.py` | classement des candidates ; génération des destructeurs |
| `tools/mw_compare.py` | `#include "include/…"`, vérification des relocations (`@sym`) |
| `tools/run_proofs.sh` | total des relocations vérifiées |
| `tools/coverage.py` | colonnes `matched`, `matched_bytes_pct` |
| `tests/mwshc/*.cpp`, `tests/mwshc/include/*.h` | preuves, contre-épreuves, en-têtes partagés |
| `symbols/proofs.csv` | 856 lignes (+780) : 203 fonctions, 546 arêtes de hiérarchie, 31 types, champs, signatures et globales |
