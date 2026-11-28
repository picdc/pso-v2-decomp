# Phase 71, lot 5 : TSetManager, TCMCharacter, loaders, TCameraCtrl

## Point d'étape

- Lot terminé. `TSetManager` : **complète** (35/35, +9). `TCMCharacter` : 23/31 (+8).
  `TCameraCtrl` (neuve) : 43/53 (+34, fichier créé). `loaders` : non repris (3 fonctions de 0,6 à
  1,4 Ko, gardées pour la fin, faute de séance). Total : **+51 fonctions**, 1 unité complétée.
- Suite complète : 1 182 fichiers, 0 échec ; `check_proofs_symbols` : 0 contradiction. Patterns
  P8.570 à P8.576. Auto-contrôle (graine 2026) : 20 fonctions tirées parmi les 51 : 20 MATCH, noms
  cohérents avec `functions.csv`.

## 1. TSetManager (8C09D460-8C09E8B4) : 26/35 → 35/35, `// @unit`

- `map_sets_alloc` 8C09D460, `map_sets_clear` 8C09D620, `map_states_reset` 8C09D790 : chaque
  boucle déclare son propre compteur (`for (long i = 0; …)`) et l'identifiant s'écrit
  `0x100 + id++` dans l'affectation (P8.570). Seize combinaisons de compteurs essayées par
  fonction : seules celles où les deux dernières boucles ont leur compteur propre correspondent.
- `object_sets_to_world_coords` 8C09DD58, `enemy_sets_to_world_coords` 8C09DEB4 : la somme des
  comptes des étages précédents est écrite dans la fonction (pas par l'inline commun), bornes
  signées `(long)floor`, `long k;` déclaré avant `long sum = 0;`, et `e` déclaré avant `floor`
  (P8.571). L'inline `floor_object_sets` modifié de même casse trois fonctions déjà prouvées.
- `EnemySetEntry` corrigé : position en +0x14, angles en +0x20 (et non +0x10, +0x1C) ; l'écart de
  2 octets restant de 8C09DEB4 venait de là.
- `object_sets_spawn_group` 8C09E4EC : `short f` et `e->flags |= 1` dans la branche « pas l'étage
  courant » (au lieu de `unsigned short f` et `e->flags = f | 1`).
- `map_enemy_sets_spawn_wave` 8C09E638, `floor_enemy_sets_unhide` 8C09E76C,
  `map_enemy_sets_spawn_wave_into_list` 8C09E8B4 : écrites sur le modèle des fonctions d'objets ;
  8C09E638 renvoie le nombre d'ennemis créés (Ghidra la voit `void`) ; 8C09E8B4 ajoute chaque
  ennemi à la `TEnemyTaskList` (capacité +0x20, nombre +0x24, tâches +0x28, clés +0x2C).

## 2. TCMCharacter (8C09B230-8C09CCC8) : 15/31 → 23/31

- Ajoutées : constructeur 8C09B230, destructeur 8C09B410, `cm_character_bind_part_models`
  8C09B58C, `setup_model_parts` 8C09B924, `draw` 8C09BCC4, `chara_proportion_grid_cell` 8C09BEE4,
  `chara_model_cache_evict_far` 8C09C7FC, `chara_model_cache_prefetch_next_part` 8C09C93C.
- Base `TObjMotion` (constructeur 8C01C488, destructeur 8C01C500, `set_motion`, `advance_motion`) ;
  `m_size` 0x144. Le constructeur et le destructeur sont définis **avant** `load_model_async` et
  `free_buffer`, et `setup_model_parts` avant `cm_character_parts_reset` et
  `cm_character_bind_part_models` : sinon mwshc les déplie (P8.420, sens « appelée après »).
- Le destructeur appelle `cm_character_parts_clear` avec `this` dans r4 alors que la fonction ne
  prend rien (preuve `void f(void)`) : appel par un pointeur de fonction converti. À relire.
- `ModelCacheEntry` restructurée en trois `TexLoad` de 0x134 octets (+0x10, +0x144, +0x278 :
  chargé, voulu, liste de textures +0x128, requête +0x130). `chara_model_class_table` : lignes de
  44 octets (`short count[8]` puis pointeurs de listes en +0x10).
- `grid_cell` : les feuilles finales s'écrivent `if (a <= b) return 6; return 7;` (P8.572).
- `evict_far` : locales en tête dans l'ordre des registres, pointeur de fin `end` (P8.406).
- `prefetch_next_part` : les deux sorties « trouvé » partagent un bloc `found:` (`goto`) en fin de
  fonction, et chaque recherche s'écrit `if (i != cur) { …; if (!has) goto found; }` (P8.573).
- `setup_model_parts` : deux variables distinctes pour les deux lectures de `chara_making_visual`,
  la seconde (`w`) déclarée en tête de fonction (r14).

### Impasses TCMCharacter

- `state_update_parts` 8C09BB50 : 13 octets (o/v échangés r13/r14, `i` et `s`). Formes : locales
  en tête (quatre ordres), lecture du visuel avant le `switch`, `s + 1` précalculé. `permute.py` :
  11 octets (3 443 essais).
- `chara_model_cache_request` 8C09CA88 : 37 octets (registres de la seconde recherche inline et de
  la recherche d'entrée libre). Formes : bornes explicites ou `cache + 16`, locales en tête,
  quatre structures du test de `key`, trois ordres des locales de l'inline. `permute.py` : 37
  octets (3 381 essais).
- `chara_proportion_cell_models` 8C09BF70 : seul manque `cmp/pz r4` mort en tête ; avec
  `long n = 3` partagé (multiplicateur et borne) et `table[i + base]`, tout le reste correspond.
  Formes essayées pour le test mort (12) : `(void)(cell >= 0)`, `(void)(cell < 0 || 0)`,
  `|| 1`, `&& 0`, `|| n`, `|| n > 3` (garde `cmp/gt`), `|| cell > 8`, `|| cell < 0`, ternaire et
  `if/else` identiques (gardent la branche), `if (cell < 0) cell = cell;`, `if (cell < 0) return;`.
  Bloque aussi `models_for_point` 8C09BFB8, qui la déplie.
- `chara_making_set_preview_motion` 8C09BC58 : le second `return` reste un `bf ; rts` séparé dans
  l'image ; formes : `if (c) {…}` imbriqué, `if/else` à trois branches, inline `cm_set_motion`
  (trois appels). 48 à 62 octets.
- `cm_character_parts_reset` 8C09B4FC : l'image copie `y = e` après la première boucle ; mwshc la
  remonte avant. Formes : blocs `{}` séparés, inlines à paramètre par valeur (deux).
- Non tentées : `chara_proportion_blend_vertices` 8C09C04C (648), `chara_proportion_apply_blend`
  8C09C2F8 (1 078).

## 3. TCameraCtrl (8C0A0DF8-8C0A2FD8), unité neuve : 9/53 → 43/53

- Fichier créé : `tests/mwshc/units/TCameraCtrl.cpp` (`@unit-partial`). Les neuf fonctions déjà
  prouvées ailleurs (8C0A0E8C, 8C0A1264, 8C0A1268, 8C0A14E0, 8C0A162C, 8C0A1638, 8C0A1768,
  8C0A1AE4, 8C0A2FD8) n'y ont pas d'`@addr`.
- Ajoutées (34) : constructeur de `TCameraModeBase` 8C0A0DF8, constructeur et destructeur de
  `TCameraBehaiv` 8C0A14E4 et 8C0A15E0, destructeur de `TCameraCtrl` 8C0A1AE8,
  `apply_requested_mode` 8C0A1B74, `update_behaviour` 8C0A1C0C, `camera_activate_mode` 8C0A1D28,
  `camera_activate_mode_and_snap` 8C0A1DDC, `camera_get_mode` 8C0A1ECC, `camera_set_target_player`
  8C0A1EDC, `camera_system_init` 8C0A1F5C, `camera_system_release` 8C0A2058, `camera_quake`
  8C0A2234, `camera_quake_custom` 8C0A22C4, `camera_behaviour_submit_request` 8C0A22E8,
  `TCameraCtrl_get_request` 8C0A23A4, `camera_ctrl_reset_request_if_unlocked` 8C0A23AC,
  `camera_restore_player_mode` 8C0A2508, `camera_pop_override_mode` 8C0A2640,
  `camera_set_view_from_object` 8C0A2660, `camera_set_eye_and_target` 8C0A26E0, `smooth_follow`
  8C0A274C, `snap_to_target` 8C0A27DC, `snap_eye_follow_look` 8C0A2898, `get_view_block` 8C0A2BB4,
  `camera_screen_update_viewport` 8C0A2BBC, `push_viewport` 8C0A2C5C, `pop_viewport` 8C0A2D04,
  `camera_screen_reset` 8C0A2DB0, `camera_reset_default_view` 8C0A2E84, `camera_screen_is_custom`
  8C0A2FB4, `camera_get_screen` 8C0A2FCC, `pull_eye_from_wall` 8C0A296C, `track_last_clear_eye`
  8C0A2A9C (rayon `csnVector`, vecteur unitaire si non nul).
- État global 8C47FAC8 : une structure (mode u8 +0, mode précédent u8 +1, u16 +2, compteur +4,
  drapeaux +8) ; l'écran 8C47FAD4 est un symbole à part (`&camera_screen` chargé directement) :
  `NjsScreen` puis rectangle de découpe (+0x14) et rapports d'aspect (+0x24, +0x28).
- `#pragma inline_depth(4)` en tête de fichier : exigé par `camera_restore_player_mode` (P8.575).
- `camera_reset_default_view` : l'image fait `flags |= ~0x200` (bogue du jeu, sans doute `&=`) ;
  reproduit tel quel. Les champs de l'écran local s'écrivent dans l'ordre de l'image (cx, cy, w, h,
  dist) : mwshc garde l'ordre des affectations.
- `update_behaviour` : `update_quake()` est dans la branche `else` (pas de tremblement quand la
  caméra se cale sur la cible).

### Impasses TCameraCtrl

- `camera_set_mode` 8C0A24A8 et `camera_push_override_mode` 8C0A25E0 : 58 octets. L'image
  écrit `mode = m` deux fois (branche `cur == m` et branche normale) puis rejoint le reste de
  `camera_activate_mode` déplié. Formes : test unique, deux appels dans `if/else`, `m != cur` en tête.
- `update_quake` 8C0A1D54 : ~100 octets. L'image calcule `f * 40`, puis `amplitude * (float)f`
  avant l'appel à `njSin` (fr15 sauvé). Formes : expression unique, temporaire pour le produit,
  temporaire pour l'angle, les deux.
- `TCameraBehaiv::request_when_player_near` 8C0A163C : 94 mots d'écart (ordre des soustractions de la
  distance, un registre r10 de plus dans l'image pour remplir la requête). Formes : comparaison
  inversée, `if` imbriqué pour `camera_ctrl`.
- Non tentées : 8C0A0ED0 (368), 8C0A1084 (374), 8C0A126C (528), constructeur de `TCameraCtrl`
  8C0A17AC (450), `run_task` 8C0A19F8 (176, code mort d'un inline sur la pile),
  `camera_cycle_target_player` 8C0A207C (384).

## 4. loaders

- Non repris dans cette séance : les trois fonctions restantes (8C03D6A4, 8C03D954, 8C03E670) ont
  170 à 1 900 octets d'écart (docs/173-units-67-lot5.md) ; la consigne les plaçait en dernier.
  Fichier `tests/mwshc/units/loaders.cpp` inchangé.

## 5. permute.py

- 8C09BB50 `state_update_parts` : 13 → 11 octets (3 443 essais, 180 s), sans correspondance.
- 8C09CA88 `chara_model_cache_request` : 37 octets, aucun progrès (3 381 essais).
- Aucune variante à pragma `opt_*` observée ou intégrée.

## 6. À vérifier par l'agent principal

- `@sym` neufs sans ligne de `globals.csv` : 8C30D0E8 `TCMCharacter_name`, 8C30D0EC
  `cm_character_bml_files`, 8C30D124 `cm_character_motion_table`, 8C30ECE8 `area_camera_table`,
  8C30ED84 `camera_default_clip`, 8C30ED10 `TCameraBehaiv_name` ; 8C47FAC8 nommé `camera_mode`
  (u8) dans `globals.csv` est en fait une structure (`camera_system` ici : mode, mode précédent,
  compteur +4 = `camera_ctrl_count`, drapeaux +8 = `camera_flags`).
- `chara_model_class_table` (8C301588, `u32[14][11]`) : lignes de 44 octets dont 8 `short` en tête.
- Destructeur de `TCMCharacter` : appel de `cm_character_parts_clear(void)` avec `this` en r4
  (pointeur converti) ; peut-être une méthode de `TCMCharacter`.
- `map_enemy_sets_spawn_wave` 8C09E638 renvoie un compte (signature `int` déjà juste).
- `#pragma inline_depth(4)` de fichier dans `TCameraCtrl.cpp` (comme `TItemLoad`).
- Écart volontaire à l'ordre des adresses (P8.574) : dans `TCMCharacter.cpp`, `setup_model_parts`
  8C09B924 est défini avant `cm_character_parts_reset` 8C09B4FC.

