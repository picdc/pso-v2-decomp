# 171 (lot 2) — Unités (phase 68) : partielles sans fichier d'unité, second lot

_2026-11-27. Chantier de `specs/067-units-74/`, worktree `wt/p68-2`. Pas de copie Ghidra : export C et
désassemblage. Sans budget d'appels ; au plus ~6 formes par écart (dix pour l'impasse notée)._

## Point d'étape

Terminé. **+72 fonctions prouvées** ; **cinq unités complètes** sur six (`str_TFontSmallLobby` 3/3,
`frontend_screen_goto` 27/27, `TObjFogCollision` 27/27, `TItemReverseTech` 20/20,
`TAdDifficultySelect` 16/16) ; `TWindowOptionCtrl` passe de 1/19 à 18/19. Six fichiers créés, tous en
`// @compiler r3ide`. Suite complète : 1 098 fichiers, 0 échec. `check_proofs_symbols` : 0 contradiction.
Patterns P8.250 à P8.257 versés dans docs/45.

## 1. Résultats par unité

| Unité | Avant | Après | Fichier | Fonctions ajoutées |
|---|---|---|---|---|
| `str_TFontSmallLobby` | 2/3 | **3/3** | `str_TFontSmallLobby.cpp` | `lobby_player_tag_text` 8C23CB64 (P8.250) |
| `frontend_screen_goto` | 21/27 | **27/27** | `frontend_screen_goto.cpp` | 8C1CCA1C, `frontend_camera_set_default` 8C1CCC10, `bank_items_sort` 8C1CCC60 et `shop_items_sort` 8C1CCE64 (P8.251), `item_is_usable_tool` 8C1CD090, `shop_item_is_single_stock` 8C1CD0E4 |
| `TWindowOptionCtrl` | 1/19 | 18/19 | `TWindowOptionCtrl.cpp` | constructeur, destructeur, `run_task`, cinq créations de fenêtres, `TWindowSoundBalance_create`, langue, juke-box, lecture et écriture du mode de son, balance, `bgm_unlock` (deux), UDP (écriture) |
| `TObjFogCollision` | 8/27 | **27/27** | `TObjFogCollision.cpp` | 19 : trois classes de zone (constructeurs, bornes, `run_task`, infos d'éditeur, ombre), destructeur de `Poison`, gestionnaire (création, constructeur, `run_task`), `fog_collision_request(s_reset)` |
| `TItemReverseTech` | 5/20 | **20/20** | `TItemReverseTech.cpp` | 15 : `game_mode_32_release`/`_run`, textures ItemRTT, `TItemReverseTech` (ctor, dtor, `run_task`), Part1 (ctor, `run_task`, rappel), Part2 (ctor de 790 octets, `run_task`), BG (ctor, `run_task`, `render`) |
| `TAdDifficultySelect` | 2/16 | **16/16** | `TAdDifficultySelect.cpp` | 14 : textures, lecture des boutons, constructeur (1 018 octets), `render`, difficulté forcée et rendue, curseur, titres, cadre, deux états, table d'états |

Total : 72 fonctions, 11 150 octets (tailles de `functions.csv` : 310 + 1 498 + 1 772 + 2 242 + 2 596
+ 2 732 ; seule system_file_get_udp_setting, 30 octets, reste à prouver).

### 1.1 Remarques de source

- **`str_TFontSmallLobby`** : le joueur a une base secondaire en +0x7E4 ; la conversion par référence
  donne la bonne allocation (P8.250). Le pool 8C345F00 commence par `"TFontSmallLobby"`, puis les codes
  de langue `J E G F S` (table 8C345EEC), `"W:"` et `" D:"`.
- **`shop_item_is_single_stock`** : les blocs des cas suivent l'ordre du source, pas l'ordre numérique
  (9, 7, 2, 4, 8, 12, 3, 5, 20, 18, 33, 17, 21, 36, 13, 14) ; l'ordre se lit dans la table de sauts.
- **`TWindowOptionCtrl`** : pool 8C34324C dans l'ordre du source (`"advr.adx"` de `run_task` avant le
  menu) ; les 33 titres sont définis avant `create_bgm_test_menu`, les 33 fichiers avant `play_jukebox`.
  `TWindowCheckBox_set_selection` prend un `short` et `set_sound_balance` deux `long` (P8.256).
  `TWindowSoundBalance_create` reçoit la fenêtre d'options en r4 sans la lire : écrite en fonction libre
  (une méthode de `TWindowOptionCtrl` donnait une contradiction de classe avec le nom en place).
- **`TObjFogCollision`** : `njPrint(long, const char *, ...)` (format poussé, P2.16) ; test de portée en
  fonction inline (`player_inside`) ; trois niveaux de constructeurs dépliés avec `#pragma inline_depth(2)`
  (P4.24), destructeurs de `TObjFogCollision` et `Switch` définis dans le fichier (sans `@addr`, prouvés
  dans `dtors.cpp` et `families_p8.cpp`) pour être dépliés dans celui de `Poison`. Sauvegarde de l'état
  Ninja dans l'ordre de `TPhotonPilla` (quatre sauvegardes, puis `|= 0x810`).
- **`TItemReverseTech`** : la chaîne `"ItemRTT.prs"` est gardée dans une locale (deux usages, r14) ;
  `case 0: break;` explicite pour la table de sauts de Part1 (P7.25) ; Part2 a sept blocs de paramètres
  dont le constructeur par défaut met u2 = v2 = 1.
- **`TAdDifficultySelect`** : dix quads de 0x20 octets (+0x34) ; affectations en chaîne écrites dans
  l'ordre inverse (P8.47) ; indice `c + 1` par une locale (P8.252) ; somme de trois appels (P8.253) ;
  `return;` dans le constructeur (P8.254) ; titre en y = 375 (l'export arrondit à 374).

## 2. Impasses (formes essayées)

- **`system_file_get_udp_setting` 8C2279E8** (`TWindowOptionCtrl`, 5 octets) : l'image remplit le délai du
  `rts` avec le second `shlr2`. Dix formes (P8.257) : retour `long`, `unsigned long`, `short` ; `& 0xF0u`,
  `>> 4u`, `/ 16u`, `/ 16`, `>> 2 >> 2`, locale intermédiaire, `== 0 … else` ; compilateurs `r3ide`, `r3`,
  `mars`. La meilleure forme reste dans le fichier, sans `@addr`.

## 3. Points pour l'agent principal

- **Bornes d'unités** : `str_TFontSmallLobby.cpp` ne contient que 8C23CB64 ; ses deux voisines
  (8C23CCF4, 8C23CD1C, `families_p14.cpp`) n'ont pas d'indice fort avec elle. Le pool 8C345F00 est aussi
  celui de `TFontSmallLobby` (8C23CA4C-8C23CB04, nom de classe en tête) : les deux fichiers forment
  peut-être une seule unité. De même, `frontend_screen_goto.cpp` commence en 8C1CCA1C (8C1CCA04 est dans
  `families_p13_reps.cpp`). À vérifier au point fixe (`translation_units.py`, extension par indice fort).
- **`TItemReverseTech`** : la table des modules 8C34D3A8 et les gabarits de caméra 8C34D3E4 /
  8C34D3F0 de `game_mode_32_init` (unité voisine, `units/game_mode_32_init.cpp`) sont dans le même bloc
  de données : `game_mode_32_init` appartient probablement à la même unité.
- Aucun fichier partagé modifié ; aucun en-tête ajouté dans `tests/mwshc/include/`.

## 4. Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 72 `@addr` ajoutés (`random.seed(2026)`, `random.sample`),
relues contre `mw_compare.py` (état) et `symbols/functions.csv` (adresse et nom en place) : **20/20
conformes** (toutes `MATCH`, adresse présente). Fonctions tirées : 8C2277B4, 8C13770C, 8C0ED4F8,
8C0ED548, 8C227718, 8C136D3C, 8C268B58, 8C0ED08C, 8C268514, 8C0ED340, 8C23CB64, 8C1376CC, 8C1CD090,
8C2270BC, 8C22788C, 8C26850C, 8C1CD0E4, 8C0EC750, 8C0ED074, 8C0ED448.
