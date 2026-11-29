# Phase 80, lot 4 : TObjPlayer (suite, 8C01E5C0-8C02CC58)

Spec : `specs/079-units-98/`. Worktree `../wt/p80-4` (branche `phase80-units-4`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra. Réglage d'unité gardé : `#pragma auto_inline
off` et `#pragma inline_depth(2)` en tête (P8.1060).

Point d'étape : arrêt par économie d'usage. Toutes les fonctions de moins de 300 octets sont
tentées. Restent les moyennes et les grosses (voir « Reste »).

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Impasses levées | Nouvelles `near` | `near` en tout |
| --- | --- | --- | --- | --- | --- | --- |
| TObjPlayer (8C01E5C0-8C02CC58) | 325/419 | 366/419 | 39 | 2 | 3 | 23 |

Le fichier `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` passe de 258 à 299 `@addr` (+41). 41 lignes
`@confirms` ajoutées. `symbols/proofs.csv` n'est pas mis à jour.

### Fonctions prouvées (41)

- Moins de 300 octets (37) : 8C01E648 (`load_player_motion_data`), 8C01FC94, 8C01FF68
  (bloc de statistiques), 8C020300, 8C020444, 8C020598 (données d'apparition), 8C020BD0
  (sphère de collision), 8C020F28, 8C0216F4 (`TObjPlayer_update`), 8C021B50 (parties attachées),
  8C0220DC, 8C022428, 8C022D94, 8C022E70 (cône avant), 8C02330C (6x29), 8C02349C, 8C023738 (6x2A),
  8C023950 (objets lâchés à la mort), 8C0245B4, 8C0248BC, 8C024C88 (montées de niveau), 8C025020,
  8C025178, 8C025E70, 8C02679C (6x2C), 8C02718C, 8C027B60, 8C028B3C (boutons de palette),
  8C028FE8, 8C029104, 8C029900, 8C029CF0, 8C029E24 (états), 8C02A340, 8C02B8F8, 8C02BE50 (6x8F),
  8C02C1D4.
- Moyennes (2) : 8C021840 (`TObjPlayer_render`), 8C0221AC (événements de phase).
- Impasses levées (2) : 8C024840 (`player_record_position_history`, phase 78 : l'historique
  commence en +0x630, P8.1303) ; 8C023884 (`sub6x2A_handler`, phase 79 : drapeau local par aide
  inline, P8.1300).

## Formes notables

- Corps de fonctions de l'unité dépliés par une aide `static inline` (l'unité est sans
  auto-inline) : 8C022BBC dans 8C02330C et 8C023738, 8C021CC0 dans 8C029900 (argument évalué avant
  le corps, P8.800), 8C02688C dans 8C02718C (P8.1304).
- `sent_by_self` (P8.1300), zéros en chaîne (P8.1301), `clamp_level` (P8.1307), `low_ram_check`
  (P8.1310), pointeur `float *` sur un multiplicateur (P8.1311), résultat `ok` (P8.1312).
- `if (a || b) return;` pour `bf fin ; bt suite ; bra fin ; nop` (P7.10) : 8C023950.
- `switch` à un cas `case 4:` (P7.26) : 8C025E70. `switch` sur une locale `long` (P8.1309).
- Paramètres : `player_phase_dispatch(…, short phase, …)` (pas d'`exts.w` après `mov.w`),
  `TFontSmallHelp_ctor(…, unsigned long id, …)` et `entity_light_set(unsigned long id, …)`
  (`extu.w` chez l'appelant), `get_effective_floor(TObjPlayer *p)` (P8.1305).
- Ordre des locales en tête (P8.406) : 8C02B8F8, 8C024C88, 8C025178, 8C0245B4, 8C022E70.

### Champs et types ajoutés (rôle tiré du code, aucun des dumps)

- `TObjPlayer` : `room_id` +0x2C, `f_0032` +0x32, `angle_x`/`angle_z` +0x60/+0x68,
  `collision_spheres` +0xDC, `action_frames` +0x180, `base_*`/`cur_*` +0x1A2..+0x1B0,
  `velocity_y` +0x31C, `phase_step` +0x30C, `animation_number` +0x360, `struggle_step` +0x370,
  `f_038C`, `f_0394`, `walk_to_pos` +0x398, `tech_lock_flags` +0x3CC, `font_small_lobby` +0x50C,
  `shrink` +0x510 (`ShrinkState`, remplace `client_id_copy`), `step_fx.effect` porté à 12 octets,
  `draw_y_offset`/`death_drop_*` +0x580..+0x588, `material` +0x58C, `appear_state` +0x5BC,
  `f_05C4`, `invincible_timer` (`long`) +0x5C8, `model_scale` +0x5EC, `collision` +0x600,
  `hold_kind`/`hold_flag` +0x6B0 (remplace le faux `pos_history[16][2]`), `kill_scores`,
  `death_scores`, `damage_scores` +0x6E4/+0x6F4/+0x704, `traps` réduit à 4 octets, `attack`
  +0x754, `team_number` +0x7B4, `telepipe` +0x7B8, `hair_object_2`/`hair_object`/`head_object`
  +0x834..+0x83C, `hair_tex`/`head_tex`/`body_tex` +0x840/+0x96C/+0xA98, `stat_block` +0xC00,
  `attack_data` +0xC24, `resist_data` +0xC54, `saved_ids` +0xC74 ; `requested_phase` devient
  `short`. Slots : 12 `v12(float, float, float)`, 13 `get_name`, 20 `v20(long)`, 57, 60, 61.
- `TItem` : slots 18 `set_equip_slot`, 31 `get_item_data`, 41 `get_motion_type`. `TItemObj` :
  `target_kind` +0xD8. `TLockOnCursor.candidates` devient `LockCandidates` (`nearest_id` +4,
  `nearest_dist_sq` +8). `PadState.pressed` +8. `CsnHit.pos` pointe sur `CsnSurface` (effets de pas
  +0x20 et +0x60). `Attack.type` devient `long` (lu en mot long par 8C029CF0).
- Structures nouvelles : `SpawnData`, `PlayerBackup` (0x42C), `LevelDelta` (12 octets),
  `Stats7` (14 octets), `PlayerStats` (0x24), `TelepipeState` (0x1C), `HoldState` (0x14),
  `CollisionSphere` (0x2C), `SubDropItem` (6x2A), `SubBattleDamage` (6x8F), `TWindowCtrl`
  partielle (`block_flags` +0x20).

## Impasses (3 nouvelles `near`)

- **8C02BC00 `battle_score_add_kill`** et **8C02BD40 `battle_score_add_death`** : registres des
  paramètres (image : joueur r12, autre r14, montant r13 ; nous : r14, r13, r12) et `tst r11 ; bf
  corps ; bra fin ; nop` sur le test du mode bataille (nous : `bt fin`). Essais : `if (!on)
  return;`, `if (on) { … }`, aide inline `battle_on()`, locales en tête. 8C02BE50 (même famille)
  est prouvée. permute.py : voir plus bas.
- **8C0219C4 `player_draw_body_model`** : l'image calcule `&p->shrink.scale` en `(p + 0x510) + 12`
  (deux fois) ; mwshc plie en `+0x51C`/`+0x520`/`+0x524`. Essais : membre `FVec3`, pointeur local
  `FVec3 *`, aide inline sur `ShrinkState *`, `float scale[3]`. Le reste de la fonction (lobby,
  `lod == 2`, ombre) est identique.

## permute.py

Une recherche (`--jobs 2 --max-minutes 3`), aucune correspondance :

- 8C02BD40 : 198 → 60 octets en 1 905 essais. Les meilleures variantes changent le sens (appels
  déplacés, `(char)n`) : rien d'utile.

## Reste (jamais tentées, 30)

8C01E920 et 8C01EF50 (constructeurs), 8C01F4F0, 8C0206C4, 8C020A24, 8C021164, 8C022718,
8C0229E0, 8C0230E4, 8C023F3C, 8C0249FC, 8C024E5C, 8C02525C, 8C025A44, 8C025C50, 8C026984
(initialisation des données 6x70 : `__construct_array` et 30 entrées d'inventaire), 8C026B18,
8C026E7C, 8C02738C, 8C027D68, 8C027FF0, 8C028264, 8C028494, 8C028860, 8C028CCC, 8C029528,
8C02A194, 8C02B2D8, 8C02C390, et 8C0258B0 (290 octets, flottants de racine de mouvement).

## Points à vérifier par l'agent principal

- `get_effective_floor` (8C02C0C4) : prototype `(TObjPlayer *p)` (paramètre non lu) ;
  `symbols/signatures.csv` dit `(void)` (P8.1305).
- `*(Word4 *)&p->death_flags = …` (8C020598, P8.1302) : forme de compilateur ; le champ réel est
  sans doute un membre structure de 4 octets.
- Noms de position nouveaux, absents de `globals.csv` : `reset_vector_8C2F2FF0` et
  `reset_vector_8C2F3008` (éléments 1 et 3 de `TObjPlayer_reset_vector_table`).
- `sub_8C39EC04` : appel de 8C021840 vers une fonction sans nom (`FUN_8c39ec04`), sans `@sym`.
- Les trois envois 6x2D/6x26/6x21 dépliés sont des copies des corps de 8C02688C, 8C022BBC et
  8C021CC0 : la fonction d'origine était sans doute `inline` dans le source.
- 8C0221AC est rangé avant 8C0220DC dans le fichier (les deux correspondent).
- Rôles incertains : `appear_state` (+0x5BC), `target_kind` (+0xD8 de `TItemObj`), `saved_ids`
  (+0xC74, +4 numéro de carte de guilde d'après `classes.h`), slots 12/20/57/60/61.
- Le domaine du joueur a des dumps patchés : rien n'en a été tiré.

## Contrôles

- `tools/mw_compare.py tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` : 299/299.
- `tools/run_proofs.sh` complet (worktree, version finale) : 1 228 fichiers, 0 échec, 0 erreur ;
  12 893 fonctions identiques à l'octet ; `units/TObjPlayer_8C01E5C0.cpp` 299/299.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (lit `symbols/proofs.csv`, non mis
  à jour ici).

## Auto-contrôle (graine 2026)

20 preuves nouvelles tirées au hasard (`random.seed(2026)`, `random.sample` sur les 41 `@addr`
nouveaux triés) : `MATCH` dans `mw_compare.py`, nom égal à `functions.csv` (préfixe `_`), ligne
`@confirms` présente, adresse dans l'unité. Résultat : **20 / 20** (8C020F28, 8C023950, 8C028FE8,
8C02B8F8, 8C020BD0, 8C022D94, 8C025178, 8C028B3C, 8C02679C, 8C022E70, 8C01E648, 8C023884,
8C01FF68, 8C020300, 8C021840, 8C025E70, 8C029CF0, 8C027B60, 8C0245B4, 8C029104).
