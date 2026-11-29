# Phase 80, lot 3 : TWindowSubAreaMapDisp, TObjAreaWarpEnding, TWindowSubItem

Sous-agent d'unités du lot 3 (spec `specs/079-units-98/`). Worktree `phase80-units-3`. Compilateur
`r3ide`, `-O4`, comme les fichiers existants. Aucun fichier partagé modifié ; `symbols/proofs.csv`
non mis à jour (intégration par l'agent principal).

## Bilan par unité

| Unité | Avant | Ajouts | Après | Fichier |
|---|---|---|---|---|
| `TWindowSubAreaMapDisp` (8C1D7EC0-8C1D95D4) | 12/37 | +25 | **37/37** (`@unit`) | `tests/mwshc/units/TWindowSubAreaMapDisp.cpp` |
| `TObjAreaWarpEnding` (8C0888CC-8C08A694) | 19/44 | +25 | **44/44** (`@unit`) | `tests/mwshc/units/TObjAreaWarpEnding.cpp` |
| `TWindowSubItem` (8C1A2CBC-8C1A434C) | 10/28 | +17 | 27/28 (`@unit-partial`) | `tests/mwshc/units/TWindowSubItem.cpp` |

Total : **+67 fonctions**, deux unités complétées. `tools/run_proofs.sh` : 1 228 fichiers, 0 échec,
12 919 fonctions recompilées. `check_proofs_symbols.py -v` : 0 contradiction.

## Notes par unité

- **TWindowSubAreaMapDisp** : la fenêtre (8 fonctions) et toutes les décorations saisonnières.
  - Fenêtre (vtable 8C2823F8, 0x80 octets) : titre +0x7C, étiquette +0x78, carte au pad +0x74,
    vitesses +0x68/+0x6C/+0x70. Le titre « Area » est une statique locale à garde (P4.17) : symboles
    `title$2` et `init$3` déclarés par `@sym` (8C4F39A0, 8C4F39A4). Le test du mode défi est un
    prédicat inline `challenge_mode_ctrl ? 1 : 0` comparé à 1 (P8.255). Les données 8C335C98 (nom,
    puis chaînes « TWindowSubAreaMapDisp », « Area », « L:Zoom in », « R:Zoom out ») fixent les
    décalages : le nom est défini dans le fichier.
  - `draw_zoom_help` et `draw_texture` prennent `WinState *` (paramètre typé, P8.1225) ; z calculé
    avant la couleur ; quadrilatères `x2 = x1 + w` (P8.1285). Le pad lit `pads[0].on` à +0x20.
  - Décorations : coeur (1), sapin (2), couronne et citrouille (`TObjBase`, modèles 2 et 3),
    21_21 (4), SonicAdv2 (5). Fabriques `create` à constructeur inline ; le constructeur
    `TObjCity_Season` reste un `jsr`. `visible(r, d)` : 800/50, 400/20 (couronne), 800/80
    (citrouille), 800/60 (21_21). `run_task` de 21_21 : aide inline qui rend 1 si le modèle existe.
  - `TObjCity_Season_EasterEgg::__ct` (8C1D87A4) : `inline_depth(2)` local (P8.1281).
- **TObjAreaWarpEnding** : réécriture en classes (`TObjColli`, `TObjWarpBase`, `TObjMapWarp`,
  `TObjMapWarpForest`, `TObjAreaWarp` et ses trois filles), fonctions C existantes gardées.
  - Données 8C30B958..8C30B9FC définies dans l'ordre (noms .nj/.njm, table BML, positions, noms de
    classes, tables de textures `{0, 1}`) : l'ordre des chaînes donne les décalages depuis
    `@stringBase0` (8C30BA00). C'était le motif d'abandon de la phase 69.
  - Constructeurs : la base `TObjWarpBase` est dépliée au niveau 1, `operator new` de
    `TWarpActivator` au niveau 2 seulement avec `inline_depth(2)` (8C088B24, 8C089278). Les filles
    Forest/Quest/Ending gardent le `jsr` vers 8C088970 à la profondeur par défaut.
  - Modèle lu par les accesseurs inline `bml_object` / `bml_motion` (comme TObjDoor, docs/45 P8 :
    sans eux, constantes et registres décalés dans les quatre constructeurs).
  - Destructeur implicite de `TObjMapWarpForest` (8C08A694) émis en fin de fichier ; il ne déplie
    les deux niveaux qu'avec `#pragma inline_depth(2)` en fin de fichier.
  - `map_warp_check_player_interaction` et `area_warp_update_prompt` : branche « prompt interdit »
    terminée par `return;`, puis `if (e) {…} else close` (P8.1284) ; locales en tête dans l'ordre des
    registres (P8.406) ; paramètre typé.
  - Ouverture du menu : `Size2f` écrit champ par champ (P8.1288) ; « Epilogue » par
    `switch (language)` (P8.1283) ; `do_warp` de Quest : `player_type` `short` +0x308 lu par un
    prédicat inline (`cmp/eq #3 ; movt`).
- **TWindowSubItem** : 17 ajouts, dont l'impasse `grey_out_traps` (8C1A3248) de la phase 69,
  levée par `(v & 0xFFFFFFF0) == -16` (P8.1280).
  - `TWindowSubItemList` (0xA0 octets) : constructeur inline dans `create_item_list` ; `auto_inline
    off` autour de `create_item_list` et de `get_cursor_value` pour garder les `jsr` de l'image
    (P8.1203). Chaîne « / » à `@stringBase0` + 0x13 (8C329524) : le nom de la liste est défini.
  - `apply_purpose_choice` et `apply_action` : ordre des `case` et `case` vides (P8.1282) ;
    `apply_sort` : `switch` à deux cas.

## Impasses et reste

- `TWindowSubItem_run_task` (8C1A343C, 1 512 octets) : non tenté (machine à 24 états, aides de
  menu à reconstituer). Seule fonction manquante de l'unité.
- Aucune autre quasi-correspondance laissée.

## permute.py

| Adresse | Départ | Résultat | Essais |
|---|---|---|---|
| 8C08A104 (`TObjAreaWarpEnding::__ct`) | 221 octets | 29 octets, sans MATCH | 3 000 (160 s) ; réglé ensuite à la main par `bml_object` |
| 8C1A4078 (`apply_purpose_choice`) | 38 octets | 38 octets | 3 001 (150 s) ; réglé à la main (ordre des `case`) |
| 8C1A3C08 (`create_purpose_menu`) | 24 octets | **MATCH** à l'essai 122 : `== (short)0xFFFFFFF0` | 124 ; forme retenue `== -16` (P8.1280) |

Aucune variante à pragma `opt_*`.

## Patterns versés dans docs/45

P8.1280 à P8.1289 (plage réservée P8.1280-P8.1299) : masque comparé à `-16`, profondeur
d'inlining des constructeurs dérivés, ordre des blocs d'un `switch` à table, `switch` à
`case 0`/`default`, `return;` en fin de branche, `q.x2 = q.x1 + w`, `<= 0`, `!(f & 1)`,
agrégat local contre champs écrits, ordre de deux tampons de pile.

## Points à vérifier par l'agent principal

- `inline_depth(2)` local dans quatre endroits (8C1D87A4, 8C088B24, 8C089278, fin de fichier de
  TObjAreaWarpEnding) : pragma d'inlining autorisé, mais le réglage d'origine du fichier source
  reste inconnu (P3.9).
- `TObjAreaWarpEnding.cpp` définit des données (tables, noms, `warp_prompt_enabled = 1`) avec
  `@sym` : vérifier que l'outil de symboles accepte ces noms (`obj_warp_object_names`,
  `obj_warp_motion_names`, `obj_warp_bml`, `TObjAreaWarpForest_texids`...). Noms de position
  seulement, confiance faible ; aucune valeur tirée des dumps.
- `FUN_8c1a42b8` gardé sous son nom par défaut (rôle : test d'équipement d'une unité de mag, non
  établi).
- Dans `TWindowSubItem.cpp`, `TItem` déclare 26 virtuels de remplissage pour atteindre +0x80/+0x84 ;
  le type `short` de `equip_slot()` vient de l'`exts.w` de l'image.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 67 ajoutées, relues contre `symbols/functions.csv` et recompilées :
20/20 MATCH, 20/20 noms cohérents avec le rôle de `functions.csv` (même classe, même méthode).
Tirage : 8C0896AC, 8C1A4268, 8C1D9490, 8C0894B0, 8C1D8EC0, 8C08960C, 8C1D8F1C, 8C1A40E0,
8C1A41F4, 8C1A3E2C, 8C1A2DA0, 8C1D87A4, 8C1A3EAC, 8C1D918C, 8C1D8138, 8C1D8520, 8C1D8A40,
8C1A3C08, 8C1D8470, 8C1A4078.
