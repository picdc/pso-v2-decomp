# Phase 71, lot 6 : TLobbyGoal, TItem, TObjEneGyaranzo, TLockOnCursor

**Point d'étape** : lot terminé. `TLobbyGoal` complétée (28/28) ; `TItem` 78/84 ;
`TObjEneGyaranzo` 30/32 ; `TLockOnCursor` (neuve) 13/36. +36 fonctions, 1 unité complétée.

## 1. Bilan par unité

| Unité | Avant | Après | Fichier |
|---|---|---|---|
| TLobbyGoal | 23/28 | **28/28** (`@unit`) | `tests/mwshc/units/TLobbyGoal.cpp` |
| TItem | 71/84 | 78/84 | `tests/mwshc/units/TItem.cpp` |
| TObjEneGyaranzo | 16/32 | 30/32 | `tests/mwshc/units/TObjEneGyaranzo.cpp` |
| TLockOnCursor | 3/36 | 13/36 | `tests/mwshc/units/TLockOnCursor.cpp` (neuf) |

Tout est compilé avec `r3ide` (`-O4`), sans pragma. Aucun fichier partagé ni en-tête modifié.
Patterns versés : P8.585 à P8.596 (docs/45).

## 2. TLobbyGoal (complétée)

- **8C241354** `TLobbyBall::run_task` (4 octets en phase 70) : `long f = … % 0xA20; sync_frame = f;`
  (P8.585). Le prototype local de `show_message_window` prend un `short`.
- **8C240D7C** constructeur : base `TObjAction` réduite à son constructeur (8C043774), sphère de
  collision locale (`ColliSphere`, 0x2C octets). `this` sur la pile (P3.5). Premier jet exact.
- **8C241040** `lobby_ball_check_goal` : quatre buts, drapeaux de `lobby_ball_sync.goal_flags`.
  L'image passe `b` à `lobby_ball_goal_send_local_walk` (8C2412CC), qui ne le lit pas (P2.46) :
  prototype corrigé (signature à revoir par l'agent principal).
- **8C24154C** `TLobbyBall::render` : locales `Vec3 d; NjsArgb c; Vec3 p;` en tête (P8.30) ; `yaw`
  est un `long` signé (P8.586) ; `(void *)lobby_toy_texlists` (P8.587).
- **8C241A2C** `collide_move_slide` : place des retours (P8.588).
- La réserve `lobby_ball_pool_prefix` (hypothèse des phases 68 à 70) est retirée : les chaînes
  `"\tC4Goal"`, `"Go!"`, `"Good Bye"` viennent des fonctions écrites.

## 3. TItem

- Ajoutées : 8C073A6C `item_object_place_on_floor` (prototype d'appel `floor_item_register(floor,
  x, z, index, d)`, P8.166 ; `angle_z = angle_x = 0`, P8.594), 8C074358 `item_data_is_out_of_range`
  (P8.588, P8.590, P8.591 ; bloc armure avant le bloc unité), 8C0744D0 et 8C0745D4
  `char_file_upgrade_inventory/bank` (`new T[n]` / `delete[]`, locales en ordre de registres
  P8.406, incrément `j++, src++`), 8C074A24 `object_tree_walk_with_callbacks` (`f` déclaré avant
  `o`), 8C074F8C et 8C074FF4 (P8.589, quasi-correspondances de la phase 70 levées).
- `InvItem` a maintenant ses champs (+0 à +7) ; les fonctions déjà prouvées n'en dépendent pas.
- **Restes** : 8C0735E4 constructeur (non tenté, 488 octets) ; 8C073B98 `update_pickup` (6 octets,
  r3/r0 du premier test ; `permute.py` : correspondance en 357 essais **seulement sous `#pragma
  opt_lifetimes off` + `scheduling off`**, non retenue, P8.326 ; cinq formes à la main sans effet) ;
  8C075220 et 8C075310 (`(unsigned char *)&d` ramène l'écart de 163 à 5 octets, P8.595 ;
  `permute.py` 3 000 essais : 5 octets) ; 8C073F88, 8C0740BC (non repris).

## 4. TObjEneGyaranzo

- Ajoutées : 8C108DEC `load_assets` (appel `new NodePointTable(objet, 54.0f, motion)`, prototype de
  l'appelant P8.173), 8C109038 `run_task`, 8C1091F8 `select_phase` (inline `gyaranzo_set_phase`,
  P8.590), 8C10942C `render` (sur le modèle de `TObjEneBeast::render`), 8C1095F4 `state_charge`,
  8C1098EC `on_hit`, 8C1099F4 `state_flinch`, 8C109B68 `state_dying`, 8C109D10
  `state_fire_missiles`, 8C109F98 `spawn_debris_chips`, 8C10A168 `spawn_node_chip` (P8.593 ;
  `end`/`i` non initialisés hors des cas 1 et 2, comme l'image), 8C10A76C `collect_targets`
  (tri à bulles de `garanz_targets`), 8C10A944 `state_appear`, 8C10AA68 `state_return_to_spawn`.
  États en `switch` (P8.592).
- Disposition complétée : champs +0x20 à +0x3E4 (voir la classe), emplacements virtuels de
  `TObjEnemyCustom` (`is_in_view3` +0x38, `can_attack` +0x58, `on_lost_target` +0x110,
  `init_from_set_entry` +0x168), fondus (`ColorFade` : `fade_in` +0x1C, `begin` +0x20, `end` +0x24,
  `is_active` +0x28 ; `CameraFade` : `begin`/`end` +0x20/+0x24).
- **Restes** : 8C108AF0 constructeur (écrit sans `@addr` : 500 octets d'écart, code 8 octets plus long
  que l'image, copies de `pos` et registres ; `permute.py` 3 322 essais : 241 octets avec une
  variante fautive) ; 8C10A294 `launch_missiles` (1 094 octets, non tenté).

## 5. TLockOnCursor (neuve)

- Fichier neuf, `@unit-partial` : 10 fonctions prouvées (8C0D91DC, 8C0D9894, 8C0D9ED0, 8C0D9EF4,
  8C0D9F18, 8C0DA040, 8C0DA190, 8C0DA1D4, 8C0DA7F4, 8C0DB228) ; 3 déjà dans les fichiers partagés
  (8C0D9234, 8C0D9238, 8C0DACA0), non recopiées.
- Entrées de 0xFC octets à +0x40, listes `{compteur, candidats[11]}` à +0x44 et +0xA0 (P8.591).
- **Restes** : 8C0DA538 `lock_on_targets_clear` (registre partagé du zéro et du compteur, 30 octets,
  trois formes) ; 8C0D91E8 destructeur (P8.596) ; 8C0D9180 constructeur d'entrée (ordre des écritures
  entrelacé avec `__construct_array`, non écrit) ; les grosses fonctions (constructeur, tri rapide,
  configuration par action, TMainCursor) non tentées.

## 6. permute.py

- 8C073B98 : correspondance sous pragma seulement (non retenue). 8C075220 : 5 octets. 8C108AF0 :
  241 octets (variante fautive). Aucune correspondance sans pragma.

## 7. Vérifications

- `tools/run_proofs.sh` complet : 1 182 fichiers, 0 échec (10 410 fonctions recompilées) ;
  `check_proofs_symbols.py -v` : 0 contradiction ; aucune ligne « À RELIRE » pour les quatre fichiers.
- Auto-contrôle (graine 2026) : 20 fonctions tirées parmi les 36 ajoutées, recompilées : 20/20
  `MATCH`, noms conformes à `functions.csv`.

## 8. Points à vérifier par l'agent principal

- Signature de 8C2412CC `lobby_ball_goal_send_local_walk` : un paramètre `TLobbyBall *` non lu.
- Prototypes d'appel différents des définitions (P8.166/P8.173) : `NodePointTable` (Gyaranzo),
  `floor_item_register` (TItem).
- `TObjEneGyaranzo` : `@confirms` ajoutés pour toutes ses fonctions (le fichier n'en avait pas).
- Variables non initialisées reproduites dans `spawn_node_chip` (8C10A168).
