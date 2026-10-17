# 36 — Unités recompilées, troisième série (phase 9, chantier US1)

_2026-10-17. Tâche T002 de `specs/008-sdk-residue-reading/tasks.md` (US1, SC-001)._

Ce chantier prolonge [28](28-units.md) et [31](31-units-2.md). Il ajoute de nouvelles **unités de traduction
complètes**, c'est-à-dire des unités de `symbols/translation-units.csv` dont toutes les fonctions sont
recompilées à l'octet par `mwshc` 2.4. Il ajoute aussi une **famille générée** de fonctions sans literal
pool. Les sources sont écrites d'après le désassemblage (`sh-elf-objdump` sur la baserom) et l'export
Ghidra (`build/decomp`). Elles ne s'appuient ni sur pso-gc ni sur le projet PAL
`finalbillybong/pso_ver2_dc_decomp`.

## Résultat

```text
$ tools/run_proofs.sh | tail -3
files: 347  as expected: 347  failed: 0  errors: 0
byte-identical functions: recompiled 2882, runtime library 44; counter-proofs failing as expected: 19
relocations of the passing proofs: 7374 of 7485 checked against the image (@sym), the rest masked
$ python3 tools/match_units.py --check | head -2      # code de retour 0
units: 966  complete: 240  partial: 568  untouched: 158
functions in complete units: 820, bytes: 44278
$ python3 tools/coverage.py --no-append | tail -3
matched          2871
matched_bytes_pct 6.30
units_complete   240
```

| | Avant (fin de phase 8) | Après |
|---|---:|---:|
| Unités complètes déclarées par `// @unit` | 158 | **221** (+63) |
| … dont 3 fonctions ou plus (critère des phases 7 et 8) | — | 32 |
| … dont 2 fonctions | — | 10 |
| … dont 1 fonction | — | 21 (6 de 4 à 8 octets) |
| Unités partielles déclarées par `// @unit-partial` | 63 | 83 (+20) |
| Unités complètes au sens de `match_units` (toutes) | 174 | **240** |
| Fonctions du jeu recompilées (`matched`) | 1 828 | **2 871** (+1 043) |
| … écrites à la main | — | **+302** |
| … familles par macro | — | +0 |
| … famille générée (`families_p9.cpp`) | — | +741 |
| Octets du code du jeu recompilés | 5,20 % | **6,30 %** (+19 498 octets) |
| … sans les familles générées (`families_p*.cpp`) | 4,20 % | **5,13 %** |
| Contre-épreuves | 17 | **19** (+2) |
| Relocations vérifiées | 6 641 / 6 721 | 7 374 / 7 485 |

Le code du jeu compte 1 767 224 octets (`match_candidates.game_functions()`). Le tableau suivant répartit
les 1 043 fonctions nouvelles, c'est-à-dire les `@addr` absents de `HEAD` (`build/p9-us1/stats.py` et
`build/p9-us1/share.py`) :

| Catégorie | Fonctions | Octets | Part du jeu |
|---|---:|---:|---:|
| Écrites à la main (unités complètes et partielles, `TWindowQuantity` étendue) | 302 | 16 534 | 0,94 % |
| Familles par macro | 0 | 0 | 0 |
| Famille générée `empty4` (`rts ; nop`) | 707 | 2 828 | 0,16 % |
| Famille générée `ret0` (`rts ; mov #0,r0`) | 34 | 136 | 0,01 % |

**SC-001** :

| Objectif | Résultat | Statut |
|---|---|---|
| Nouvelles unités complètes ≥ 60 | 63 | atteint, voir la réserve ci-dessous |
| Nouvelles fonctions écrites à la main ≥ 250 | 302 | atteint |
| Part des octets > 5 % hors familles générées | 5,13 % | atteint |
| Part des octets > 6,5 % au total | 6,30 % | **non atteint**, il manque environ 3 500 octets |

Réserve sur le nombre d'unités : 21 des 63 unités n'ont qu'une fonction. Six d'entre elles (4 à 8 octets)
sont des méthodes triviales qu'une borne de `translation-units.csv` isole. Ce sont `TOKey_8C0823A0`,
`TItemEquipBase_8C0E74A4`, `vt8C271724`, `vt8C26D23C`, `vt8C26D6EC` et `TWindowMessage_8C217D98`. Sans
ces six unités, on compte 57 unités. Avec le critère des phases 7 et 8 (au moins 3 fonctions), on en
compte 32.

Ce qui manque pour atteindre 6,5 % :

- Les initialiseurs statiques volumineux (`__sinit` de `TBoss4Type1/2/3`, `TObjEneSlimeOne`, environ
  3 500 octets) sont des copies de vecteurs très ordonnancées, et n'ont pas été tentés.
- Les grandes familles restantes (`TObjNpcMaleTall_create` ×23, `TObjNpcNHW00_create` ×14, soit
  7 700 octets) sont des `create` de PNJ, bloqués par l'ordonnancement de `this` (voir [31](31-units-2.md)).

## Méthode

1. **Choix des unités.** On part des unités non complètes, triées par octets restants
   (`build/p9-us1/ulist.py`). Deux scripts aident à écarter les unités bloquées :
   - `risk.py` compte les `jsr` dont le délai a plusieurs candidats parmi r4 à r7 ;
   - `blockscan.py` repère « `this` en dernier ».

   On a écarté les PNJ, les portes et les `create` à constructeur inline suivi d'appels.
   `build/p9-us1/famscan.py` cherche aussi les unités auxquelles il ne manque qu'une fonction. Il en a
   trouvé 129, dont les gestionnaires de sous-commandes et les petites tâches.
2. **Écriture.** Chaque unité a son fichier `tests/mwshc/units/<unité>.cpp`, qui commence par
   `// @unit <nom>`, ou par `// @unit-partial <nom> (manque : …)`. Il contient des lignes
   `@hypothesis` et `@confirms`, et des lignes `@sym` pour chaque relocation. Les classes et structures
   sont locales au fichier. Un seul en-tête est nouveau : `include/root2d.h`, qui contient :
   - `vt8C272C8C` ;
   - `vt8C275580`, avec x, y, w et h en +8 ;
   - `Rect4f` ;
   - le `DrawContext` du rendu 2D, avec l'origine en +0 et +4, x et y en +0x10 et +0x14, `time` en +0x30
     et `depth` en +0x34 ;
   - `text_draw_set_params`, `draw_texture_8C19A908` et `draw_texture_8C19AAD4` ;
   - `operator delete[]` (`@sym 8C18E370 __dla`).
3. **Itération.** `build/p9-us1/C.sh` compile et compare, puis affiche les premières lignes divergentes.
   Deux scripts essaient des variantes : `try.py` (remplacements sur une copie) et `fnvar.py` (variantes
   d'une fonction). `v/perm.py` essaie les 120 ordres de déclaration de cinq locales. Une unité
   partielle ne garde `@addr` que pour les fonctions qui correspondent. Les autres restent écrites,
   sans `@addr`, et le `(manque : …)` dit pourquoi.
4. **Destructeurs déplacés.** Le destructeur est cité dans l'unité qui le contient. Six destructeurs
   quittent `dtors.cpp` :
   - `TSwitch` ;
   - `vt8C271110` ;
   - `TItemReverseTechCtrl` ;
   - `vt8C26C668` ;
   - `vt8C27D5D0` ;
   - `vt8C270D90`.

   Pour cela, `dtors.cpp` a été régénéré par
   `python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp --skip 8C0A9FDC,8C0AB0B8,8C0ABC4C`,
   ce qui donne 375 destructeurs. Aucune adresse n'est citée deux fois, hors contre-épreuves.
5. **Famille générée.** `match_candidates.py` gagne deux genres sans literal pool :
   - `empty4`, de représentant `vt8C26C7FC_v05` ;
   - `ret0`, de représentant `vt8C26C7FC_v13`.

   Les deux représentants sont écrits à la main dans `units/vt8C26C7FC.cpp`. La commande
   `--emit-families tests/mwshc/families_p9.cpp --kinds empty4,ret0` écrit 741 fonctions
   `extern "C"`, sous leur nom de `functions.csv`. Ces fonctions sont comptées à part, comme
   `families_p8*.cpp`.
6. **Preuves.** `symbols/proofs.csv` reçoit 1 084 lignes : une par fonction, classe ou globale
   confirmée. Les 6 lignes des destructeurs déplacés pointent désormais vers leur unité. Le script est
   `build/p9-us1/mkproofs9.py`.

## Unités par famille

Notation : `n/m` = fonctions recompilées / fonctions de l'unité. Les unités complètes sont en gras.

### Système, mémoire, entrées

- **`heap`** (6/6), sur les enveloppes `syMalloc`/`syCalloc`/`syFree` ; `THeap` (5/6, `heap_free` diverge par
  les registres).
- **`unit_8C01D7BC`** (6/6, répétition de la manette), **`unit_8C010080`** (4/4, VMU), **`unit_8C17BE60`**
  (4/4, boucle principale), **`unit_8C033C18`** (5/5), **`unit_8C033D18`** (3/3), **`unit_8C03F2CC`** (2/2,
  `object_tree`), **`unit_8C187484`** (3/3), **`unit_8C263470`** (5/5), **`unit_8C26BB00`** (4/4),
  **`unit_8C1BE36C`** (5/5), **`unit_8C16205C`** (2/2), **`unit_8C21F858`** (2/2), **`unit_8C03B7F8`** (2/2),
  **`unit_8C1A7930`** (2/2), **`unit_8C0E9E48`** (2/2), **`unit_8C103E90`** (3/3), **`unit_8C11935C`** (4/4),
  **`unit_8C1A9F28`** (3/3), **`areas_8C1A79EC`** (3/3).
- **`vt8C270D90_8C09B174`** (2/2) : chargeur de code relogeable. `rel_apply_relocations` construit un objet
  local (vtable 8C270D90, ctor et dtor inline), applique les relocations du pied de 0x20 octets et rend
  le point d'entrée.
- Partielles : `unit_8C09ED28` (1/2), `unit_8C21F8E8` (10/12), `unit_8C08233C` (1/2), `unit_8C19A48C` (1/2),
  `unit_8C11AC98` (2/3), `unit_8C184E90` (2/3), `unit_8C1A6A4C` (2/4), `unit_8C244924` (6/7),
  `unit_8C0DE788` (5/7).

### Sous-commandes réseau

- **`subcommand_handlers_8C0370F8`** (3/3 : 6x02, 6x03, 6x04).
- Une fonction chacune :
  - **`subcommand_handlers_8C054448`** (6x0B, état d'objet de carte) ;
  - **`…_8C1887C8`** (6x67) ;
  - **`…_8C192FDC`** (6x63) ;
  - **`…_8C1A75E4`** (6x75) ;
  - **`…_8C1DCF64`** (6x06, carte de guilde) ;
  - **`…_8C2087E0`** (6x73) ;
  - **`…_8C21FB94`** (6x07, chat par symboles) ;
  - **`…_8C266890`** (6x93).

### Tâches et objets (`TObject`)

- **`TSwitch`** (15/15).
- **`THunterGuildSeqOnlineTask_8C052214`** (5/5).
- **`TAdLoadQuest`** (4/4).
- **`TItemReverseTechCtrl`** (4/4) : saisie au clavier du code « URAENDING ». Quand le code est complet
  et qu'aucun périphérique Maple n'est branché (`buStat` sur les ports 0 à 3), le jeu appelle
  `change_sequence(32)`.
- **`TObjItemLight_8C1AB88C`** (4/4).
- **`vt8C26C7FC`** (5/5).
- **`vt8C270F84`** (5/5).
- **`vt8C271110`** (4/4).
- **`vt8C272410`** (3/3).
- **`vt8C272CCC`** (4/4).
- **`vt8C274524`** (12/12, fondu).
- **`vt8C275580`** (5/5).
- **`vt8C27D598`** (4/4).
- **`vt8C27DC3C`** (4/4).
- **`vt8C282828`** (4/4).
- **`vt8C28D294`** (6/6).
- **`vt8C26D0C0`** (3/3).
- **`vt8C26C668`** (2/2).
- **`vt8C27D5D0`** (2/2).
- **`vt8C26CEF4_8C03B368`** (1/1) et **`vt8C26CED8_8C03B3E8`** (1/1) : code chiffré de 0x100 octets,
  copié, déchiffré par `psov2_decrypt_load_rel_code` puis exécuté.
- Méthodes isolées :
  - **`TOKey_8C0823A0`** ;
  - **`TItemEquipBase_8C0E74A4`** ;
  - **`vt8C271724`** ;
  - **`vt8C26D23C`** ;
  - **`vt8C26D6EC`** ;
  - **`TObjEneGyaranzo_8C178520`** ;
  - **`TItemWpnFrameVisit_8C1ABE94`**.
- Partielles :
  - `TItemEffFlame` (4/5) ;
  - `TItemLockCountCtrl` (13/14) ;
  - `TMemberCheck` (2/4) ;
  - `TObject_8C185CE8` (3/4) ;
  - `vt8C26C9D0` (5/6) ;
  - `vt8C273768` (2/3) ;
  - `vt8C27FBF4` (2/3) ;
  - `vt8C26D1BC` (25/26, champs du menu de debug).

### Rendu et fenêtres

- **`TWindowQuantity`** (existante, +3 → 7/7).
- **`TWindowBase_8C0E285C`** (2/2).
- **`TWindowSetLevelUp_8C0DDEFC`** (1/1).
- **`TWindowMessage_8C217D98`** (1/1).
- **`TObjEnemy_8C0F7EA4`** (1/1) : matière constante teintée.
- **`TObjEneSlimeOne_8C100470`** (1/1) : rendu des pièces du slime.
- Partielles : `TWindowDuelResult` (5/6) et `text_tags` (16/19).

## Recettes nouvelles

> Synthèse par thème de toutes les recettes : [45-codegen-patterns](45-codegen-patterns.md). Cette section reste la trace chronologique de la phase 9.

- **`-cw_inline noauto`** : une fonction définie avant ses appelants reste un appel, comme dans l'image.
  Unités concernées : `unit_8C01D7BC`, `TItemLockCountCtrl` et `unit_8C03B7F8`. On peut aussi définir la
  fonction appelée après ses appelants (`switch_flag_is_set_current_floor`).
- **Constante dans une locale** (`long sector = 0x800`) : garde le `mul.l` au lieu d'un décalage.
- **Ordre des déclarations et ordre des affectations.**
  - L'ordre des déclarations fixe l'attribution des registres.
  - L'ordre des affectations fixe l'ordre du code.
  - On peut donc déclarer une variable et ne l'affecter qu'après l'appel (`unit_8C1A9F28`).
  - Les 120 ordres de cinq locales s'essaient automatiquement (`v/perm.py`, `rel_apply_relocations`).
- **Permutation des affectations** : corrige l'ordre des écritures (`unit_8C11935C`, `object_tree`).
- **Opérandes d'une addition** : `f->off + (unsigned long)base` et `base + f->off` ne produisent pas la même
  séquence (`mov.l @r5,r7 ; add r3,r7` contre `mov r3,r7 … add r0,r7`).
- **Variadique CW** : le dernier paramètre nommé passe sur la pile (`njPrint(long loc, const char *fmt, ...)`).
- **Adresses des locales** : la dernière locale déclarée reçoit l'adresse la plus basse.
- **`switch` sur un `unsigned char`** : produit un double `extu.b`. Il faut ajouter le `case` vide manquant
  pour que la table de sauts corresponde (`vt8C27DC3C`). Un `switch` à un seul cas produit `bt` puis
  `bra` (`expand_tag`).
- **`strcmp` inline** : `while ((c1 = *p1++) == (c2 = *p2++)) { if (!c1) return 0; } return c1 - c2;`,
  avec `p1` et `p2` de type `const unsigned char *`.
- **Pointeurs de méthode** dans un tableau statique local : correspondent (`TWindowDuelResult`).
- **Test mort** `if (r) return r; return r;` (`vt8C282828`).
- **Constantes négatives** : écrire `x - -25.0f` (`unit_8C103E90`).
- **Paramètres sans extension** : un paramètre `short` n'a pas d'`exts.w`, un `signed char` n'a pas
  d'`exts.b` (6x93 : `switch_flag_set(short, short)`).
- **Tests de drapeau** : `!(f & 0x100)` produit `tst ; movt`. Un prédicat matérialisé
  (`long on = cond ? 1 : 0; return !on;`) produit `subc`.
- **Assertion inline** : `for (short i = 0; i < sizeof(g)/sizeof(g[0]); i++) if (*p++) for(;;);`. La
  comparaison est non signée parce qu'elle vient de `sizeof`.
- **Forme de la borne** : `!(i > 0xB9F)` garde le `cmp/gt` de l'image, alors que `i <= 0xB9F` donne
  `cmp/ge` (6x0B ; contre-épreuve `xfail_bound_form.cpp`).
- **Test d'une adresse globale** : `if (o && tableau)` est replié par mwshc. L'image teste le registre ;
  seule l'écriture `(src = tableau) != 0` reproduit ce test (`vt8C26CEF4` ; contre-épreuve
  `xfail_address_fold.cpp`).
- **Appel virtuel par un slot donné** : on déclare les méthodes virtuelles `v04` … `vNN` à la suite de
  celles de `TObject`. Le slot +0x74 correspond à `v27` (6x63), le slot +0x1C à la deuxième méthode
  ajoutée (6x0B).
- **Copie de structure** : une affectation de structure de 0x3C ou 0x80 octets produit la boucle `dt` de
  l'image (6x07, 6x06).
- **Initialiseur statique** (essai, non versionné) : un objet global à constructeur inline produit
  `___sinit_*` à l'identique (8C28E294). Les initialiseurs partagent le nom de leur unité dans
  `translation-units.csv`, ce qui rend `@unit` ambigu ; ils n'ont pas été comptés.

## Écarts (unités partielles)

La cause dominante reste le **blocage de l'ordonnanceur** déjà étudié en phase 8 : l'image termine un
autre argument dans le délai du `jsr`, alors que mwshc y termine `this` ou r4. Il touche :

- `TWindowDuelResult::render` ;
- `vt8C27FBF4` (ctor) ;
- `TMemberCheck` (ctor) ;
- `unit_8C184E90` ;
- `unit_8C11AC98` ;
- `unit_8C1A6A4C` ;
- `text_tags` (3 fonctions) ;
- `vt8C26D1BC` (v05).

Les autres écarts tiennent à l'**attribution des registres** ou à l'**ordonnancement des calculs
d'adresse** :

- `THeap::heap_free` ;
- `unit_8C09ED28` ;
- `unit_8C08233C` ;
- `unit_8C19A48C` ;
- `TObject_8C185CE8` ;
- `TItemLockCountCtrl` (ctor, registre de l'adresse de `memset`) ;
- `unit_8C244924` et `unit_8C0DE788` (écritures flottantes nombreuses) ;
- `TItemEffFlame::run_task` ;
- `vt8C273768`.

Deux cas portent sur les **extensions** :

- `unit_8C21F8E8` (double `extu.w` puis `extu.b`) ;
- `vt8C26C9D0` (`update`).

`TObjEnemy_8C21CA68` a été abandonné : l'image garde le mot de contrôle dans r13/r14, ce qu'aucune
variante essayée ne reproduit. L'ébauche est dans `build/p9-us1/v/`.

## Contre-épreuves

| Fichier | Hypothèse | Résultat |
|---|---|---|
| `xfail_bound_form.cpp` | `i <= 0xB9F` au lieu de `!(i > 0xB9F)` (sous-commande 6x0B) | 0/1, échoue comme attendu |
| `xfail_address_fold.cpp` | `if (o && tableau)` au lieu de `(src = tableau) != 0` (`vt8C26CEF4::run_task`) | 0/1, échoue comme attendu |

Les 17 contre-épreuves antérieures échouent toujours comme attendu.

## Contradictions avec d'autres chantiers (fichiers non modifiés)

Les recompilations contredisent ou précisent les points suivants de `symbols/`, sans que ces fichiers aient
été modifiés :

- **Signatures** (`signatures.csv` et Ghidra) :
  - `FUN_8c0c553c` prend (`Vec3 *de`, `Vec3 *vers`, `Vec3 *sortie`, `float pas`).
  - Le premier paramètre de `TObjPlayer_create` (8C01E790) est un `long` (u16 promu, avec `extu.w`).
  - Celui de `player_send_teleport` (8C02A438) est un `short`.
  - `TParticleCtrl_ctor2` (8C0A7354) prend 7 arguments.
  - `FUN_8c08233c` prend (`short`, `long`). `find_door_key_by_id` prend un u16 et compare `m_id` (+6).
  - `FUN_8c0a23a4` prend `camera_ctrl`.
  - `njPrint` prend (`loc`, `fmt`, `...`).
  - `switch_flag_set` et `switch_flag_clear` prennent (`short`, `short`), sans extension. Le premier
    argument vient de +6 de la commande 6x93, le second de +4 ; Ghidra annonce l'ordre inverse.
  - `vt8C26D6EC_v14` prend un u16.
- **Fonctions** (`functions.csv`) :
  - 8C011E9C à 8C011ED8 sont six enveloppes de `syMalloc`, `syCalloc` et `syFree`. Les noms `malloc9` et
    `free9` y apparaissent deux fois chacun.
  - Fonctions non bornées : 8C1A6AD8, 8C223924, 8C223A8C, 8C2214C4 et 8C221500.
- **Globales et structures** :
  - `game_mode` (8C42D600) est une structure (écritures en +8 et +0xC), pas un u32.
  - `area_step_sounds` (8C293AD6) a des entrées de 8 octets.
- **Classes** :
  - `vt8C26C9D0` a un destructeur non virtuel et son vptr en +0x20.
  - `vt8C26D21C` est la base des champs du menu de debug.
  - `vt8C272C8C` est une racine (vptr en +4). `vt8C275348` est aussi une racine, avec son vptr en +0x14
    et ses données en +0 à +0x10.
  - `vt8C270D90` est un objet local de 0x40 octets (base +0x20, taille +0x24, entrée +0x28), pas une
    tâche.
- **Noms d'analyse** :
  - `TObjEnemy_draw` (8C0F7EA4) et `TObjEnemy_draw_8C21CA68` ne dessinent pas. Ils sauvegardent l'état
    3D et posent une matière constante.
  - `TObjEneGyaranzo_update_8C178520` agit sur une petite structure (flottant +0, drapeau +0x18), pas sur
    les champs de `TObject` que Ghidra lui prête.
  - `FUN_8c267da8` teste la présence d'un périphérique Maple sur les ports 0 à 3.
  - La méthode virtuelle +0x1C des entités de carte reçoit (`état`, `1`) (6x0B).

## Fichiers

- `tests/mwshc/units/` :
  - 83 fichiers nouveaux : 63 unités complètes et 20 partielles (l'ébauche abandonnée de
    `TObjEnemy_8C21CA68` reste hors du dépôt) ;
  - `TWindowQuantity.cpp` étendu.
- `tests/mwshc/include/root2d.h` (nouveau).
- `tests/mwshc/dtors.cpp` : régénéré, avec 6 destructeurs déplacés.
- `tests/mwshc/families_p9.cpp` : généré, 741 fonctions.
- `tests/mwshc/xfail_bound_form.cpp` et `tests/mwshc/xfail_address_fold.cpp` : les deux contre-épreuves.
- `tools/match_candidates.py` : genres `empty4` et `ret0`, et en-tête de la phase 9.
- `symbols/proofs.csv` : +1 084 lignes, 6 lignes déplacées.
