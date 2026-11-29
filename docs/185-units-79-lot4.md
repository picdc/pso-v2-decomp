# Phase 82, lot 4 : TObjPlayer (suite, 8C01E5C0-8C02CC58)

Spec : `specs/081-shc-1/`. Worktree `../wt/p82-4` (branche `phase82-4`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra. Réglage d'unité gardé : `#pragma auto_inline
off` et `#pragma inline_depth(2)` en tête (P8.1060). Aucun `#pragma opt_*`.

Point d'étape : arrêt par économie d'usage. 18 des 30 fonctions jamais tentées sont faites (de la
plus petite à 8C029528, 528 octets ; 8C022718 sautée). Restent les 12 plus grosses (voir « Reste »).

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Nouvelles `near` | `near` en tout |
| --- | --- | --- | --- | --- | --- |
| TObjPlayer (8C01E5C0-8C02CC58) | 366/419 | 379/419 | 13 (5 440 octets) | 5 (1 800 octets) | 28 |

`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` passe de 299 à 312 `@addr` (+13) et de 23 à 28 `near`.
13 lignes `@confirms` ajoutées. `symbols/proofs.csv` n'est pas mis à jour.
`tools/mw_compare.py` : 312/312. `tools/run_proofs.sh` : 1231 fichiers, 0 échec, 13 212 fonctions.
`tools/check_proofs_symbols.py -v` : 0 contradiction.

### Fonctions prouvées (13)

| Adresse | Taille | Nom | Remarque |
| --- | --- | --- | --- |
| 8C028CCC | 334 | `player_palette_use_recovery_item` | `switch` à 13 cas, table de sauts |
| 8C027D68 | 348 | `char_file_part1_fill_from_local_player` | P8.1500 |
| 8C028264 | 362 | `player_backup_char_data` | locales en tête (P8.406) ; slots 21/22 |
| 8C020A24 | 364 | `player_respawn_teleport_6x24` | `__construct_array` explicite, 6x24 |
| 8C02738C | 370 | `player_update_photon_blast_trigger` | aides booléennes (bits 31 et 0) |
| 8C026E7C | 382 | `TObjPlayer_update_facing_and_palette` | P8.1502 |
| 8C02A194 | 410 | `player_send_status_flag_changes` | slot 85, deux 6x0D |
| 8C0229E0 | 416 | `player_preview_stats_with_item_id` | slot 25 ; `float m` d'abord |
| 8C025A44 | 464 | `player_move_with_collision` | P8.1505 ; slot 19 rend `long` |
| 8C025C50 | 476 | `player_displace_with_collision` | P8.1503 |
| 8C0206C4 | 484 | `TObjPlayer_reset_spawn_position` | P8.1504 ; `new TForceOperate` |
| 8C027FF0 | 502 | `player_save_to_char_data` | P8.1506 |
| 8C029528 | 528 | `LocalPlayer_death_update` | P8.1501 ; aide de 8C02947C |

## Formes notables

- Corps dépliés par aide `static inline` (l'unité est sans auto-inline) : 8C02947C
  (`create_return_city_window`) dans 8C029528 ; 8C023D38 (`create_inventory`) et des copies de
  8C023DF0 / 8C023F00 (`equip_item_list`, `assign_item_ids`) dans 8C023F3C. 8C023D38 et 8C02947C
  appellent maintenant leur aide (toujours MATCH) ; 8C023DF0 et 8C023F00 gardent leur corps écrit en
  place (l'appel à l'aide permutait leurs registres).
- `d[0] = !x ? 0 : f(x, …)` (P8.1500). `long v` testé en `(short)v` (P8.1501).
- Base d'une sous-structure par pointeur local (P8.1502) ; `LockTargets` en `+0x430`.
- Sortie par chute vers le `return 0` final (P8.1503). Ou de quatre appels (P8.1504).
- `float d = f(); d += champ;` (P8.1505). `if (*q) { f(*q, e); q++; }` (P8.1506).
- Ordre des déclarations : locaux de pile, le premier déclaré en haut (P8.30) dans 8C020A24, 8C025A44,
  8C0230E4 ; registres (P8.406) dans 8C028264 (`t`, `hp`, `tp`), 8C020A24 (`n`, `c`, `o`, `w`),
  8C0229E0 (`float m` avant `lo`, `hi`).
- Branches dans l'ordre de l'image : `if (f & 3) { appel virtuel } else { envoi }` (8C02A194).
- `__construct_array(e, (void *)client_id_entry_ctor, 0, 8, 13)` écrit en clair (le nom de la fonction
  doit rester `extern "C"`), comme `action_palette.cpp`.

### Champs et types ajoutés (rôle tiré du code, aucun des dumps)

- `TObjPlayer` : `motion_frame` +0xF8, `motion_speed` +0x100, `motion` +0x130 typé `NjMotionH *`,
  `last_attacker_id` +0x1B6, `attack_ptr`/`resist_ptr` +0x33C/+0x340, `sent_entity_flags` +0x368,
  `forward` +0x3A4, `chain_timer` +0x4A8, `battle_status[8]` +0x6DC. Slots : 15 `add_exp(long)`,
  19 `snap_to` rend `long`, 85 `apply_status_effect(Attack)`.
- `TItem` : `inventory_flags` +0xEC ; slots 21 `apply_bonuses`, 22 `remove_bonuses`,
  25 `add_preview_bonuses`, 27 `discard`, 36 `add_count` (noms de `units/TItem.cpp`).
- `PadState.held` +0. `LockCandidates` détaillé (`second_id`, `second_dist_sq`, `LockPair f_10`).
  `TLockOnCursor` : `targets` (`LockTargets`, +0x430 ; `locked_target_id` devient `targets.cur.id`).
  `AttackData` : `atp_lo`/`atp_hi` en tête.
- Structures nouvelles : `NjMkeyF`, `NjMdata2`, `NjMotionH` (motion Ninja), `Sub6x70Item`,
  `Sub6x70Items` (compte + 30 entrées, 0x34C), `PlayerData6x70`, `SpawnPoint` (20 octets),
  `LockedTarget`, `LockTargets`, `LockPair`, classe `TForceOperate` (constructeur seul).
  `SubTeleport` est déplacée plus haut dans le fichier (sans effet sur le code).

## Impasses (5 nouvelles `near`)

- **8C0258B0 `player_motion_root_step_velocity`** (290) : interpolation de la clé Z de la piste de
  position (`NjMdata2`, clés de 16 octets), deux fois (`frame` puis `frame + motion_speed`), puis
  `njSin`/`njCos`. Prologue et boucles justes ; écart dans l'interpolation : l'image calcule la durée
  (`k1 - k0` en flottant) avant `v0`, `v1`, `t0`, et garde `frame` en fr15 puis y met le résultat ;
  mwshc charge `v0` d'abord et met `frame` en fr4 (167 octets). Essais : expression en une ligne,
  locales `d`, `v0`, `dv`, `t0` dans cinq ordres, `return` composé, `frame = lerp(…)` pour réutiliser
  la variable, aide inline ou non.
- **8C026984 `player_data_6x70_init`** (306) : une seule instruction : l'image a `mov r0,r13 ; bra ;
  nop`, mwshc met `mov r0,r13` dans le délai ; le pool se décale (197 octets). Essais : boucle `for`,
  `while`, `long i` dans la boucle, aide d'entrée, accès indexé sans pointeur (P8.1507).
- **8C023F3C `player_rebuild_inventory`** (364) : 5 octets : registres de l'aide `assign_item_ids`
  dépliée (image : entrée r12, compte r11, emplacement r10 ; nous : r10, r11, r12). Essais : six
  ordres de paramètres et de locales, corps écrit en place (pire, 14 à 17 octets).
- **8C024E5C `sub6x30_handler`** (388) : 37 octets : `p` en r12 et le booléen de `is_flag4` en r14
  dans l'image, l'inverse chez nous. `sent_by_self` (P8.1300) et les drapeaux déclarés à l'envers
  (`ok7` d'abord) ont réduit l'écart de 80 à 37 octets. Essais : locales sans valeur initiale,
  `long f4`, `unsigned short id`, corps dans un `if`.
- **8C0230E4 `TObjPlayer_pick_up_item`** (452) : la valeur du `switch (it->data1_0)` est gardée en r4
  dans l'image (`extu.b r0,r4 ; tst r4,r4 ; … mov r4,r0 ; cmp/eq #1,r0`), en r0 chez nous ; tout le
  reste est décalé de 2 octets (222 octets). Essais : locale `unsigned char`, `long`, `unsigned long`,
  cast, cas 3 en tête, `default`, cas permutés, chaîne de `if` (pire : `cmp/hs`).

## permute.py (4 appels, `--jobs 2 --max-minutes 3`)

| Fonction | Départ | Meilleur | Remarque |
| --- | --- | --- | --- |
| 8C0258B0 | 96 lignes | 23 octets | seulement avec `#pragma opt_propagation off` (ne compte pas) : piste, la propagation de copies de `frame` |
| 8C026984 | 197 octets | 107 octets | en déplaçant des écritures sans rapport et `char i` : faux, rejeté |
| 8C023F3C | 5 octets | 5 octets | 1 656 essais |
| 8C024E5C | 37 octets | 37 octets | 1 692 essais |

## Points à vérifier

- `TObjPlayer_pick_up_item` (8C0230E4) est le slot 74 de `TObjPlayer` (`add_item` dans la classe) :
  la définition est `extern "C"` (nom de `functions.csv`), en `near`.
- `entity_spheres_hit_nearby_object_at(p, p, &np)` (8C025C50) : le premier argument n'est pas lu par
  l'appelée ; l'image laisse `r4 = p`. Passer `p` est la seule forme qui ne charge rien.
- `battle_rules_get_death_tech_level_up` est déclarée `long` ici (P8.1501) ; elle rend un `mov.w`.
- `memset_wrap_8C16B650` est C++ dans `units/TPlyItem.cpp` ; déclarée `extern "C"` ici (la relocation
  est vérifiée par adresse).
- Le rôle « remise à zéro des vitesses » de 8C025A44/8C025C50 et les codes rendus (0 à 4) sont lus dans
  le code ; aucun nom nouveau de fonction n'est proposé.

## Reste (12 fonctions jamais tentées)

8C028860 (540, `local_player_can_interact` déplié : `near` connue), 8C0249FC (574), 8C028494 (612),
8C026B18 (618), 8C022718 (654, sœur de 8C0229E0 : même copie `w`/`r`/`base`), 8C02525C (656),
8C02C390 (676), 8C021164 (836), 8C01F4F0 (872), 8C01EF50 (950), 8C02B2D8 (994), 8C01E920 (1 028).

## Auto-contrôle (graine 2026)

20 éléments tirés par `random.seed(2026)` dans 49 (13 preuves, 5 `near`, 13 champs, 7 slots,
8 patterns), relus contre `mw_compare.py`, le fichier d'unité et docs/45 : **20/20 conformes**.
Les champs tirés (`forward`, `battle_status`, `atp_lo`, `held`, `motion_speed`) sont lus par des
fonctions prouvées, sauf `motion_speed` (fonction `near` 8C0258B0 : décalage +0x100 relu dans le
désassemblage).
