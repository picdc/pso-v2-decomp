# 14 — Preuves par recompilation (chantier 3)

_2026-10-16. Tâches T009 à T012 de `specs/002-functions-globals-proof/tasks.md` (US3, FR-007,
SC-005)._

Une hypothèse de nommage ou de typage devient une **preuve** quand une source C++ écrite à la
main, qui l'encode, se recompile avec `mwshc` 2.4 en un code **identique à l'octet** à celui de
l'image. Seuls les octets couverts par une relocation (adresses d'appel et de globales,
inconnues avant l'édition de liens) sont masqués. Une **contre-épreuve** change une seule
hypothèse (un type, un slot, un drapeau de compilation) et doit échouer.

## Résultat

```text
$ tools/run_proofs.sh
tests/mwshc/item_count.cpp               proof          OK (3/3 functions match)
tests/mwshc/item_list.cpp                proof          OK (1/1 functions match)
tests/mwshc/player_handlers.cpp          proof          OK (7/7 functions match)
tests/mwshc/runtime_lib.c                library        OK (44/44 functions match)
tests/mwshc/tobject.cpp                  proof          OK (9/9 functions match)
tests/mwshc/xfail_opt_level.cpp          counter-proof  OK (fails as expected: 0/2 functions match)
tests/mwshc/xfail_signedness.cpp         counter-proof  OK (fails as expected: 0/3 functions match)
tests/mwshc/xfail_vtable_slot.cpp        counter-proof  OK (fails as expected: 0/1 functions match)
---
files: 8  as expected: 8  failed: 0  errors: 0
byte-identical functions: recompiled 20, runtime library 44; counter-proofs failing as expected: 3
```

- **20 fonctions recompilées** à l'identique (objectif SC-005 : au moins 10) ;
- **44 fonctions du runtime** identiques à celles de la bibliothèque `MSLRuntimeDC.LIB` du kit,
  comparées sans recompilation ;
- **3 contre-épreuves**, chacune échouant comme prévu ;
- hypothèses couvertes : signé/non signé, tailles et offsets de champs, offsets de vtable,
  signatures de handlers, runtime, niveau d'optimisation (6 types, objectif : 3).

`symbols/proofs.csv` liste les 72 entrées confirmées (`address,symbol_file,item,hypothesis,
proof_file`). Le fichier est tenu à la main. Chaque adresse y est une étiquette `@addr` du
fichier de preuve cité.

## Commandes

```bash
tools/run_proofs.sh                 # toute la suite ; 0 = conforme, 1 = écart, 2 = outils absents
tools/run_proofs.sh -v              # avec le détail de chaque fonction
tools/run_proofs.sh tests/mwshc/tobject.cpp
python3 tools/mw_compare.py tests/mwshc/tobject.cpp           # un fichier
python3 tools/mw_compare.py --diff tests/mwshc/tobject.cpp -O2 # désassemblages côte à côte
```

La suite dure moins d'une seconde. Elle a besoin de `wibo`, de `mwshc.exe` (hors dépôt, cf.
[11-mwshc-verification](11-mwshc-verification.md)), de `MSLRuntimeDC.LIB` (même source, dossier
`Runtime_DC`) et de `build/baserom.bin`. S'il manque l'un d'eux, `run_proofs.sh` le nomme et
sort avec 2 : c'est une étape optionnelle du pipeline. Variables : `MWSHC_DIR`, `WIBO`,
`MW_RUNTIME_DIR`.

> **Correction (phase 6, [24-matching](24-matching.md))** : le niveau **varie selon l'unité de traduction**. Les handlers 6x (8C02Axxx–8C02Cxxx) sont en `-O2` : le « prédicat matérialisé » (`movt ; tst ; bt`) est le code `-O2` d'une condition rangée dans un `int`, et l'index de `player_array` y est écrit par décalage explicite (`tests/mwshc/player_o2.cpp`, 12 fonctions). `TObject` et `TObjRain` exigent `-O3` ou plus. La conclusion « `-O3` ou plus » ci-dessus ne vaut donc que pour les unités testées alors.

## Format des fichiers de preuve

Fichiers `tests/mwshc/*.c|*.cpp`. En-tête (contrat `contracts/files.md`) :

```text
// @hypothesis <texte>                    ce que la recompilation confirme
// @confirms <fichier de symboles> <adresse|type>      zéro ou plusieurs
// @expect-fail                           contre-épreuve : aucune fonction ne doit correspondre
```

Deux annotations ajoutées par ce chantier, lues par `tools/mw_compare.py` :

```text
// @flags -O4                             drapeaux mwshc ajoutés après ceux par défaut
// @library MSLRuntimeDC.LIB ptmf.o       pas de compilation : compare un membre de la bibliothèque
```

Puis une ligne `// @addr ADDR symbole` avant chaque fonction comparée. Le symbole est le nom ELF
exact ou une sous-chaîne unique du nom décoré (`get_count`). Pour une bibliothèque,
`membre:symbole` désigne un symbole défini dans plusieurs membres. Un membre est nommé tel que
l'archive le stocke (16 caractères au plus : `staticinitialize`), avec `#N` pour le N-ième
membre de même nom (`exceptionhandler#2`).

Règle de `run_proofs.sh` : un fichier normal passe si toutes ses fonctions correspondent. Une
contre-épreuve passe si elle compile et si **aucune** fonction ne correspond. Une erreur de
compilation compte comme une erreur (code 2), jamais comme un échec attendu.

## Preuves et hypothèses confirmées

### `item_count.cpp` : `TItemObj` (3 fonctions, preuve de [11](11-mwshc-verification.md))

`get_count` 8C0E7640, `remove_count` 8C0E76D4, `add_count` 8C0E7714 : slots 34/35/36 (vtable
+0x90/+0x94/+0x98), vptr en +0x18 après les champs de `TObject`, compteur en +0x144 stocké XOR
sa propre adresse. Ajout de ce chantier : les annotations. **`remove_count` prend un `long`
signé** (`cmp/ge`), `add_count` un `unsigned long`.

### `tobject.cpp` : la classe de base `TObject` (9 fonctions)

| Adresse | Fonction | Ce que la correspondance établit |
|---|---|---|
| 8C0330E4 | `TObject::TObject(TObject *parent)` | ordre des écritures ; sur DC le constructeur **n'écrit pas** `m_name` (contrairement à pso-gc) ; chaînage `add_parent` inline |
| 8C03311C | `TObject::~TObject()` | destructeur Metrowerks : drapeau `short` en r5 (`exts.w` puis `cmp/pl`) ; `operator delete` = `obj_heap->heap_free(this)` (`obj_heap` 8C4EA2E0, `heap_free` 8C122B3C) ; bit 0x20 `DISALLOW_DESTRUCTION` |
| 8C0331C0 | `delete_children` | `delete` sur un enfant passe par le destructeur virtuel, slot 0 = vtable +0x08, avec le drapeau 1 |
| 8C0331E4 | `run_tasks` | `run_task` = slot 1 (+0x0C) ; drapeaux 0x0F/0x01/0x02/0x04/0x08/0x20 ; **exige -O3 ou plus** |
| 8C0332A4 | `render_nodes` | `render` = slot 2 (+0x10) ; bit 0x10 `DISALLOW_RENDER` |
| 8C0332D8 | `render_shadows_for_each_node` | `render_shadows` = slot 3 (+0x14) ; sur DC, **pas de test du bit 0x100** |
| 8C0333FC | `set_parent` | `remove_parent` puis `m_up = parent` puis `add_parent`, tout inline |
| 8C033470 | `log` | saut terminal (`jmp`) vers `debug_print` 8C011EFC |
| 8C03347C | `all_parents_unqueued_for_destruction` | remonte `m_up`, teste le bit 0x01 |

Le type `TObject` de `objects.h` est confirmé champ par champ : `name` +0, **`flags` u16 non
signé** +4 (`extu.w`), `id` +6, `prev`/`next`/`up`/`down` +8 à +0x14, vptr +0x18. La source est
écrite d'après le désassemblage et la structure de pso-gc. Le code de pso-gc n'est pas recopié :
ses macros sont remplacées par des méthodes inline (`kill_children`, `link`, `unlink`).

### `player_handlers.cpp` : handlers 6x et `TObjPlayer` (7 fonctions)

| Adresse | Fonction | Ce que la correspondance établit |
|---|---|---|
| 8C021EF8 | `get_player_by_id(int)` | **paramètre signé** (`cmp/ge` contre 12) ; 0xFFFF → NULL ; `player_array[id]` (8C42D92C, `TObjPlayer *[12]`) |
| 8C029C60 | `sub6x0E_handler(G_ClearNegativeStatusEffects_6x0E *)` | recherche du joueur inline ; appel virtuel du **slot 59 (vtable +0xF4)** |
| 8C03B6B8 | `sub6x87_handler(G_ShrinkPlayer_6x87 *)` | `size` f32 en +4 ; `TObjPlayer` +0x514 \|= 1 ; f32 +0x518 = size |
| 8C03B750 | `sub6x88_handler(G_RestoreShrunkenPlayer_6x88 *)` | `TObjPlayer` +0x514 &= ~1 |
| 8C1EFC20 | `sub6x89_handler(G_SetKillerEntityID_6x89 *)` | `killer_entity_id` u16 en +4, copié en `TObjPlayer` +0x1B6 (u16) |
| 8C02BAC0 | méthode de `TObjPlayer` appelée par 6x81 | `flags_350` (u32 +0x350) \|= 0x10000000 (pas de drop d'arme à la mort) |
| 8C02BB8C | méthode de `TObjPlayer` appelée par 6x82 | `flags_350` &= ~0x10000000 |

Signatures de `signatures.csv` confirmées : le handler reçoit en r4 un pointeur sur la
structure newserv, et l'en-tête `G_ClientIDHeader` est {u8 subcommand, u8 size, u16 client_id}.

### `item_list.cpp` : `TItemList::get_item` (1 fonction)

8C1698EC ne rend pas seulement `*(this+0x20)`. La fonction appelle
`TObject::all_parents_unqueued_for_destruction` sur l'item, ce qui prouve qu'il dérive de
`TObject`, et rend NULL si l'item ou l'un de ses parents attend sa destruction.

### `runtime_lib.c` : le runtime C++ est `MSLRuntimeDC.LIB` (44 fonctions)

Toutes les fonctions de 8C18D360 à 8C18EF84, sauf quelques-unes, sont identiques à l'octet
(relocations masquées) à des fonctions de la bibliothèque `MSLRuntimeDC.LIB` du kit
(`cpluslib`, `exceptionhandler` ×2, `newdelete`, `staticinitializers`, `nmwexception`,
`compressednumbers`, `ptmf`, `strcpy`, `abort_exit`, `l_divs/l_divu/l_mods/l_modu`, `startup`).
L'ordre dans l'image suit l'ordre des membres de l'archive. Ce n'est pas une recompilation : les
noms de la bibliothèque deviennent `certain`, au même titre qu'une signature SDK. Le point
d'entrée `_start` est en 8C18EF54.

Le code de `_abort` existe deux fois dans l'image (8C18E8E4 et 8C18ECB8), car il est identique
à `dthandler` de `nmwexception`. L'adresse 8C18ECB8 est retenue parce qu'elle jouxte `_exit`,
dans l'ordre du membre `abort_exit.o`. Pour la même raison, `terminate`, `unexpected` et
`duhandler` (trois copies chacun) ne sont pas étiquetés.

### Contre-épreuves

| Fichier | Changement unique | Effet observé |
|---|---|---|
| `xfail_signedness.cpp` | `get_player_by_id(unsigned long)` ; `remove_count(unsigned long)` ; `TObject.flags` en `short` | 1 octet de différence chacune : `cmp/hs` au lieu de `cmp/ge` (deux fois), `exts.w` au lieu de `extu.w` |
| `xfail_vtable_slot.cpp` | méthode appelée par 6x0E au slot 58 | littéral 0xF0 au lieu de 0xF4 (1 octet) |
| `xfail_opt_level.cpp` | `get_player_by_id` et `run_tasks` en `-O2` | `mov #4 ; mul.l` au lieu de `shll2` ; constantes non sorties de la boucle |

## Corrections que ces preuves imposent (non appliquées ici)

Les fichiers concernés appartiennent à d'autres chantiers. L'agent principal décide de leur
application.

1. `symbols/signatures.csv` 8C021EF8 : `get_player_by_id(u32 client_id)` devient
   **`TObjPlayer * get_player_by_id(s32 client_id)`** ; confiance `certain`.
2. `symbols/signatures.csv` 8C0E76D4 : `TItemObj_remove_count(TItemObj * this, u32 n)` devient
   **`s32 n`**.
3. `symbols/compiler-runtime-labels.txt` : les helpers de division s'appellent
   **`__l_divs`** (8C18ECD0), **`__l_divu`** (8C18ED70), **`__l_mods`** (8C18EE08) et
   **`__l_modu`** (8C18EEBC), pas `__mw_sdiv`, `__mw_udiv`, `__mw_smod` et `__mw_umod`. Les noms
   déjà présents (`__ptmf_test`, `__destroy_global_chain`, `__call_static_initializers`,
   `__register_global_object`) passent de `probable` à `certain`. 36 autres fonctions du runtime
   peuvent être nommées, en `certain` : la liste est dans `symbols/proofs.csv`, et le nom C est
   le nom ELF moins un `_` initial.
4. `symbols/types/objects.h`, `TObjPlayer` : ajouter `u16 killer_entity_id` en +0x1B6 (6x89),
   `u32 shrink_flags` en +0x514 (bit 0) et `f32 shrink_size` en +0x518 (6x87/6x88). `flags_350`
   bit 0x10000000 est confirmé par le code.
5. `symbols/method-names.csv` 8C0332D8 `TObject_render_shadows_for_each_node` : la confiance peut
   passer de `probable` à `certain`. Le comportement DC diffère de pso-gc : pas de test du
   bit 0x100.
6. `symbols/signatures.csv` 8C1698EC : compléter la note de `TItemList_get_item` (NULL si l'item
   est en attente de destruction).
7. [11-mwshc-verification](11-mwshc-verification.md) et [07-compiler](07-compiler.md) : le
   code USA est compilé en **-O3 ou plus**. `-O2` échoue sur `run_tasks` et sur l'indexation de
   `player_array`, alors que `-O3` et `-O4` passent partout. Aucune fonction testée ne sépare
   `-O3` de `-O4` (les preuves utilisent `-O4`, comme pso-gc). Le projet PAL compile en `-O2`
   et obtient le décalage par une écriture explicite (`(int)((unsigned)x << 3)`, recette CW10
   de son livre de recettes). Notre lecture : un seul drapeau explique deux effets indépendants,
   le décalage et la sortie des constantes de boucle. Elle reste une hypothèse forte, car la
   version PAL de 2002 peut avoir été compilée autrement.

Indices **sans preuve à l'octet** (fonctions non reproduites, cf. impasses) :
`TObjPlayer.player_type` (+0x308) est lu avec `exts.w` puis comparé à 2 (8C03B712, 8C02BAE8).
C'est donc probablement un `s16`, et non le `u16` d'`objects.h`. `G_SetPlayerBattleTeam_6x90.
team_number` est testé par `cmp/pz` (8C02BBBE), donc probablement `s32`, copié en `TObjPlayer`
+0x7B4.

## Recettes CodeWarrior observées (mwshc 2.4, SH-4)

> Synthèse par thème de toutes les recettes : [45-codegen-patterns](45-codegen-patterns.md). Cette section reste la trace chronologique de la phase 3.

- **Signé ou non signé** : `cmp/ge` ou `cmp/gt` pour une comparaison signée, `cmp/hs` ou `cmp/hi`
  pour une non signée. Un champ `u16` lu est suivi de `extu.w`, un `s16` de `exts.w`. Chaque
  type donne exactement un octet de différence (contre-épreuves).
- **Appel virtuel** : `mov.l @(24,r4),r0` (vptr en +0x18) puis `mov.l @(off,r0),r0`. Au-delà de
  +0x3C, l'offset passe par un littéral : `mov.l #off,r2 ; add r0,r2 ; mov.l @r2,r0`. Le slot vaut
  (off − 8) / 4, car la vtable commence par deux mots d'en-tête.
  > **Correction (phase 10)** : entre +0x40 et +0x7C, l'offset est un `mov #off,r2`, pas un littéral
  > (8C14E396, `floats.cpp`) ; le littéral ne vient qu'à partir de +0x80. Voir
  > [45 P4.13](45-codegen-patterns.md#p413-appel-virtuel) et [43](43-proof-feedback.md).
- **`delete p`** sur une classe à destructeur virtuel : `tst p ; bt` puis appel du slot 0 avec
  `mov #1,r5`. Le destructeur teste son drapeau par `exts.w r5 ; cmp/pl`, puis appelle
  `operator delete`, inline si la classe le définit inline.
- **Constructeur** : rend `this` (`mov r4,r0` dans le délai de `rts`) et écrit le vptr en premier.
- **`x &= ~1`** sur un mot : `shlr ; shll` en `-O2`. En `-O3` et plus, dans une boucle, la
  constante est sortie dans un registre sauvegardé (`mov.l #0xFFFFFFFE,r12`).
- **Index de tableau de pointeurs** : `shll2` en `-O3` et plus, `mov #4 ; mul.l ; sts macl` en
  `-O2` quand l'index est un `int`.
- **Inlining** : une fonction définie avant son appel dans l'unité est inlinée si elle est
  petite, y compris une fonction non `inline`. Pour qu'un handler appelle `get_player_by_id`
  au lieu de l'inliner, il faut la définir **après** lui. La récursion est inlinée sur un niveau
  par défaut. `#pragma inline_depth(n)`, entre `#pragma push` et `#pragma pop`, règle cette
  profondeur fonction par fonction.
- **Ordre des lectures** : lire le flottant avant de modifier l'entier (`float size =
  cmd->size;` avant `flags |= 1`) reproduit l'ordonnancement de 6x87.
- **`bool` n'est pas un mot-clé** avec les drapeaux par défaut : `inline bool f()` donne
  « illegal use of 'inline' ». Il faut `-bool on`.
- **Recherche de joueur** : la même séquence (`cmp/eq 0xFFFF`, `cmp/ge 12`, `shll2`,
  `mov.l @(r0,rN)`) apparaît inline dans les handlers de l'unité 8C029xxx et 8C02Bxxx, et en
  appel de 8C021EF8 dans les autres unités. C'est une fonction inline d'en-tête doublée d'une
  copie hors ligne.

## Échecs et impasses

| Cible | Ce qui a été essayé | Pourquoi ça échoue | Statut |
|---|---|---|---|
| Prédicat matérialisé `movt rN ; tst rN,rN ; bt` : 6x90 (8C02BBBC), envoi de 6x88 (8C03B6F8), famille 6x1B/1C/7A/7B/81/82 (8C02BA5C…) | `!(x<0)`, `(x>=0)!=0`, `?:`, variable `int`/`char`/`bool` (`-bool on`), méthode inline renvoyant la comparaison, `>>31`, casts `unsigned char`/`short`, `-O0` à `-O4`, `-opt nopeephole` | mwshc compile toujours le test en branche directe (`bf`/`bt`). L'original calcule le booléen avec `movt`, puis le teste. L'écriture d'origine reste inconnue (macro ? fonction hors ligne inlinée tardivement ?) | ouvert ; le reste de ces fonctions correspond |
| Profondeur d'inlining de la récursion (`render_nodes` 0 niveau, `render_shadows_for_each_node` 2 niveaux, défaut 1) | `-cw_inline level=N`, `auto`, `noauto`, `deferred`, `off`, mot-clé `inline` | aucun réglage global ne donne les deux à la fois. `-inline none` (le réglage de pso-gc sur GC) rend `render_nodes` mais plus le reste | contourné par `#pragma inline_depth` ; source d'origine inconnue |
| `__ptmf_test` (8C18EC64) recompilé en C | corps C, `-O0` à `-O4`, `-sym on`, `-g` | le corps correspond (3 tests, `mov #0/#1`), mais l'original garde un pointeur de cadre (`mov r15,r14`) et une sortie unique. La bibliothèque est compilée avec d'autres réglages, ou en assembleur inline | remplacé par la comparaison avec `MSLRuntimeDC.LIB` (identique) |
| `__l_divs` et les autres helpers de division | — | assembleur pur (`div0s`/`div1`), pas de source C possible sans recopier les octets | prouvés par la bibliothèque |
| `-O3` contre `-O4` | toutes les preuves aux deux niveaux | aucune différence sur ces 20 fonctions | ouvert |
| `TObject_log` virtuel (slot 4 selon `method-names.csv`) | — | le corps ne dépend pas du caractère virtuel | non prouvé |

**Bogue corrigé dans `mw_compare.py`.** Les relocations n'étaient jamais masquées. L'analyse
du texte de `readelf -S` décalait la colonne `Inf` quand la colonne `Flg` était vide, ce qui est
le cas des sections `.rela.text`. Le masque portait donc sur la section 0. `item_count.cpp` n'a
aucune relocation, d'où un 3/3 correct malgré le bogue. L'en-tête ELF est désormais lu avec
`struct`. Autres ajouts, compatibles avec l'existant (`item_count.cpp` reste à 3/3) :
`--diff`, `@flags`, `@library`, les symboles `NOTYPE` des sections exécutables (runtime en
assembleur), la priorité au nom exact, et le code 2 pour les erreurs d'outil.

## Fichiers

| Fichier | Rôle |
|---|---|
| `tools/run_proofs.sh` | rejoue la suite, résumé, codes 0/1/2 |
| `tools/mw_compare.py` | compile ou extrait, puis compare fonction par fonction (`--diff`) |
| `tests/mwshc/*.cpp`, `runtime_lib.c` | preuves et contre-épreuves (aucun octet de la baserom) |
| `symbols/proofs.csv` | les 72 entrées confirmées |
