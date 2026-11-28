# Phase 70, lot 3 : unités sans fichier d'unité

**Point d'étape** (fin du lot) : 106 fonctions prouvées dans quatre fichiers neufs. Aucune unité
complète. Fichiers verts, `check_proofs_symbols` sans contradiction. Restent 45 fonctions
(quasi-correspondances, une impasse, grosses fonctions non tentées), listées plus bas.

## Unités

| Unité | Plage | Ajoutées | État | Fichier |
|---|---|---|---|---|
| TItem | 8C0735CC-8C0756A0 | 51 | 71/84 | `units/TItem.cpp` |
| TSetManager | 8C09D460-8C09E8B4 | 22 | 26/35 | `units/TSetManager.cpp` |
| TWindowBase | 8C0DB534-8C0DCBE8 | 15 | 17/28 | `units/TWindowBase.cpp` |
| TObjCMMainMenu | 8C096AB0-8C0984DC | 18 | 24/36 | `units/TObjCMMainMenu.cpp` |

Tout est compilé avec `r3ide` (`-O4`). Aucun pragma. Aucun fichier partagé n'est modifié. Aucun
en-tête neuf : chaque fichier déclare ses classes.

## Faits notables

- **TItem** (vtable 8C26E500, fille de TObjColli) : table triée `item_table` (insertion,
  retrait, recherche dichotomique dépliée dans `sub6x61_handler`), paquets 6x59, 6x5A, 6x5D, 6x5E,
  6x61 (constructeurs inline des paquets, P8.460), état Ninja sauvé et restauré, code d'objet
  chiffré par son adresse (`encoded_item_code ^ &encoded_item_code`). Slots nommés d'après
  `slot-names.csv` (slot 31 `get_item_data`, slot 27 `discard`, slot 74 du joueur
  `pick_up_item`).
- **TSetManager** : `run_task` appelle une table statique locale de deux pointeurs de membres
  (`map_d_dat_sets_create`, thunk 8C09DBC8). Les sets d'objets (0x44 octets) et d'ennemis
  (0x48 octets) sont deux types distincts. Le pool de chaînes 8C30DA2C (« ad.dat », « d.dat »,
  « TSetManager », message d'erreur) est reproduit par l'ordre des littéraux et la définition de
  `TSetManager_name` dans le fichier. `set_entry_list_resolve_create_index`,
  `camera_eye_within_dist_sq` et `object_set_entry_create` reçoivent `this` (TSetManager) en
  premier argument sans le lire : écrites en fonctions C à premier paramètre explicite.
- **TWindowBase** : deux constructeurs (racine `window_root` ou parent donné), `init`, ouverture
  et fermeture (`close_and_destroy` déplie `close`), recherche des fenêtres qui se chevauchent.
  Les champs +0x24 et +0x28 sont des entiers (Ghidra les type `f32`).
- **TObjCMMainMenu / TObjCMCamera** : tests d'état écrits en `switch` (P8.450) ; la caméra a une
  table statique locale de cinq pointeurs de membres indexée par la globale `cm_camera_state` ;
  le menu appelle l'action de l'entrée choisie par une table globale de pointeurs de membres
  (P8.457).
- `set_entry_list_to_world_coords` et ses deux variantes lisent `b` (bloc de la carte) avant de
  l'avoir écrit si le premier `room` vaut -1 : c'est la forme de l'image (registre r14 non
  initialisé), gardée telle quelle.

## Restes

- **Quasi-correspondances** (forme gardée sans `@addr`) :
  - TItem : `update_pickup` 8C073B98 (6 octets, premier test de `entity_flags` dans r3) ;
    `sub6x5D_handler` 8C073F88 (permute : 43 octets) ; `sub6x5E_handler` 8C0740BC (booléen
    `!is_local` matérialisé par `movt`, quatre formes) ; `weapon_draw_push_constant_material`
    8C074F8C et `weapon_draw_restore_material_state` 8C074FF4 (relecture de
    `_nj_control_3d_flag_` après la copie du matériau) ; `item_set_code_byte1/2` 8C075220,
    8C075310 (registres de l'inline `TItem_init_code_xor`, permute : 162 octets).
  - TSetManager : `map_sets_alloc` 8C09D460 et `map_sets_clear` 8C09D620 (registres des boucles,
    permute : 35 octets), `map_states_reset` 8C09D790 (permute : 14 octets),
    `object/enemy_sets_to_world_coords` 8C09DD58, 8C09DEB4 (r9/r10 échangés, permute : 18
    octets), `object_sets_spawn_group` 8C09E4EC (constante -1 non gardée, permute : 15 octets).
  - TWindowBase : `overlaps_rect` 8C0DC924 (registres du dernier test, permute : 18 octets).
- **Impasse** : `TWindowCtrlMain_mark_overlapped_windows` 8C0DCBE8 : l'image appelle
  `next_overlapping` par `jsr` alors que mwshc la déplie (définie plus haut). Une forme exacte
  demanderait `#pragma auto_inline off`, qui casserait `close_and_destroy` (qui déplie `close`).
  Peut-être une autre unité.
- **Non tentées** : TItem 8C0735E4 (constructeur), 8C073A6C, 8C074358, 8C0744D0, 8C0745D4,
  8C074A24 ; TSetManager 8C09E638, 8C09E76C, 8C09E8B4 ; TWindowBase 8C0DB670, 8C0DB794,
  8C0DB938, 8C0DBB64, 8C0DBCF0, 8C0DBFCC, 8C0DC158, 8C0DC354, 8C0DC508 ; TObjCMMainMenu
  8C096C58, 8C096E44, 8C0971D4, 8C0973BC (constructeur), 8C0975A0, 8C097A8C, 8C097BCC,
  8C097DE8, 8C097EF0, 8C0981E4, 8C0983D0, 8C0984DC.

## Formes essayées (impasses)

- 8C074F8C / 8C074FF4 : copie de structure `NjsArgb`, copie par inline à pointeurs, copie typée
  en mots (`Save16`), ordre des affectations. Une variante ne correspond que sous
  `opt_common_subs off` + `opt_propagation off`.
- 8C073B98 : `!(f & m)`, `!(m & f)`, `claimed() != 0`. Variante à `opt_lifetimes off` +
  `scheduling off` seulement.
- 8C0740BC : `long is_local` puis `if (!is_local)`, inline renvoyant `r`, `r == 0`, `f() == 0`,
  variable `remote = !is_local`.
- 8C0DC924 : trois formes du dernier test (`if (… > pos->y) return …`, `if (pos->y < …)`,
  négation).

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C0746E0 `item_table_insert` | MATCH sans pragma (278 essais) : `unsigned long count, id` (P8.458), intégré lisiblement |
| 8C09E1A8 `object_create_table_find` | MATCH sans pragma (16 essais) : ordre des déclarations (P8.453), appliqué aussi à 8C09E350 |
| 8C09D824 `map_d_dat_sets_init` | MATCH avec pragma ; ordre des instructions recopié sans pragma, correspond (P8.454) |
| 8C074F8C | MATCH avec pragma seulement (P8.326) |
| 8C073B98 | MATCH avec pragma seulement |
| 8C075220 | 162 octets, rien |
| 8C09D790 | 14 octets |
| 8C09DD58 | 18 octets |
| 8C09E4EC | 15 octets |
| 8C09D460 | 35 octets |
| 8C0DC924 | 18 octets |
| 8C073F88 | 43 octets |
| 8C0740BC | départ 123 octets |

Treize appels, trois correspondances intégrées (deux directes, une réécrite sans pragma).

## Patterns versés dans docs/45

P8.450 à P8.460 (onze, plage du lot P8.450 à P8.464).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 106 `@addr` des quatre fichiers, recompilées et comparées une à une
(nom de l'image et `MATCH`) : **20/20 conformes**.
