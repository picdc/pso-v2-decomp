# Phase 84, lot 4 : TLobby, TObjPlayer (8C01E5C0), TObjAction (8C043774)

Lot de grosses fonctions jamais tentées (brief `lot4.txt`), plus les proches de TLobby.
Compilateur `r3ide`, `-O4`. Aucun nom ni type tiré des dumps (joueur et lobby : dumps patchés).
Aucun pragma `opt_*`. TObjPlayer garde `auto_inline off` + `inline_depth(2)` (P8.1060).

## Bilan par unité

| Unité | Avant | Après | Prouvées (octets) | Proches nouvelles |
|---|---|---|---|---|
| TLobby | 105/108 | 106/108 | 1 (386, `online_begin_registration`) | 0 |
| TObjPlayer (8C01E5C0) | 379/419 | 385/419 | 6 (3 674) | 2 (`TObjPlayer_reset`, `player_recompute_stats_for_level`) |
| TObjAction (8C043774) | 76/92 | 78/92 | 2 (1 192) | 1 (constructeur) |

Total : 9 fonctions, 5 252 octets. Aucune unité n'est complète.

### TLobby (`tests/mwshc/units/TLobby.cpp`)

- 8C0156D0 `online_begin_registration` : prouvée. Chaque cas du choix de serveur finit par
  `if (!r) return;` avant `break;` (le test dupliqué de P8.1523), puis
  `switch (r) { case 0: return; … }` sans `if (r)` (P8.1560). P8.1523 est corrigé.
- 8C016340 `TLobby_make_team_handle_input` (29 octets, inchangé). Essai borné : `diff` en
  `signed char`, `char`, `long` ; champ `difficulty` en `signed char` ou `char` (60 octets, pire).
  L'image charge la difficulté sans `extu.b` et l'étend à l'appel.
- 8C01B484 `TPacket_open_for_client` (6 octets, inchangé). Essais : `4000 + x`, constante en
  locale, `local_slot` en locale, `client += 4000`. permute.py 3 min : 6 octets.

### TObjPlayer (`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`)

Prouvées :

- 8C028860 `player_execute_palette_slot` (540) : `switch` sur le type d'action ; l'aide
  `local_can_interact` en chaîne `||` qui finit par `return 0; return 1;` (P8.1563) ;
  `default: return 0;`. Champs nouveaux : `tech_id` (+0x3C0), `palette.blast_id` (+0x41C),
  slot 14 `on_palette_action(short)`.
- 8C0249FC `player_check_level_up` (574) : `DisplayStats` (0x1A octets) à constructeur inline à
  affectations chaînées ; conditions `!(lv > 199)` ; `TItem *it` déclaré en tête et partagé par les
  deux boucles (P8.1564).
- 8C028494 `char_file_clamp_stats` (612) : `signed char *d`, locales en tête dans l'ordre des
  registres (P8.406), `d[7] & 0xFF` (P8.1565).
- 8C026B18 `player_data_6x70_fill` (618) : `SpawnData` complété (+0x08 à +0x13C) ; une variable
  par boucle d'objets équipés (P8.1564) ; `bonus_hp`/`bonus_tp` passés en `short` (P8.1567).
- 8C022718 `player_preview_stats_with_item_data` (654) : `if (d && st) { …; return 1; } return 0;`
  (P8.1563) ; bornes par `clamp_int` avec `((short *)get_player_max_stats(p))[k]`.
- 8C02C390 `player_clamp_stats_to_class_max` (676) : `else if (v > max)` (P8.1566) ; le PV (indice 3)
  n'a pas de `else` entre ses deux tests, comme l'image.

Proches :

- 8C02525C `player_recompute_stats_for_level` : 20 octets. Restent la troisième boucle (registres
  e/i/objet r11/r12/r13 dans l'image, r12/r13/r8 ici) et la borne 199 testée sur le paramètre r5.
  Essais : borne écrite à la main (53 et 48 octets), trois formes d'aide inline, ordres de locales en
  tête, variables propres à la troisième boucle. permute.py 3 min : 20 octets.
- 8C021164 `TObjPlayer_reset` (placée en fin de fichier, pour ses déclarations) : 246 octets.
  Copie inline de 8C020444 (`reset_action_state`) ; l'ordonnancement des littéraux de cette copie
  diffère (r1/r5). Trouvé : branche `!is_player_type(p, 2)` d'abord ; l'appel 8C02C1D4 reçoit `p`
  (P8.1568). Essai : corps recopié sans aide inline (même code). permute.py 3 min : 230 octets.

Non tentées (usage) : 8C01F4F0 `TObjPlayer_ctor3` (872), 8C01EF50 `TObjPlayer_ctor2` (950),
8C02B2D8 `battle_rules_apply_to_players` (994), 8C01E920 `TObjPlayer_ctor` (1 028).

### TObjAction (`tests/mwshc/units/TObjAction_8C043774.cpp`)

Changement de modèle : base `TObjMotion` (constructeur 8C01C488 seul déclaré) ; membre
`PSOV2Encryption crypt` (+0x1D4, 8C0380A0/8C0380D0) ; `StatusSlot status[5]` (+0x2C0, constructeur
8C026B04) à la place des 15 champs `perm_`/`temp_`/`atk_`/`def_`/`stun_` (renommage mécanique,
les 76 fonctions restent identiques) ; `target` (+0x334), `resist` (+0x340), `AtkParams` complété
(`atp_lo`, `atp_hi`, `ata`).

- 8C04555C `is_target_in_attack_range` (560) : prouvée. `if` imbriqués (P8.1563), remise à zéro de
  la cible en `else` final, pointeur de sortie par une locale (P8.1562).
- 8C043D18 `entity_compute_derived_stats` (632) : prouvée du premier coup sur le modèle de
  `npc_compute_derived_stats`.
- 8C043774 constructeur : proche, 14 octets. Trouvé : membre `ZeroLong` à constructeur inline en
  +0x314 (P8.1561, 241 → 36), `i != 3` pour la première boucle, deux compteurs, `unsigned long j`
  avec `(long)j < 5`. Reste l'ordre des arguments de `__construct_array` (littéral 0x2C0 chargé en
  tête). Essais : `PSOV2Encryption_init` en fonction C (pire), pointeur local, casts de `entity_id`,
  type du paramètre de `init`, affectations chaînées, aides inline, types des compteurs (20 formes).
  permute.py 2 × 3 min : 25 puis 14 octets (forme gardée : `unsigned long j`).
- 8C04A718 : fragment (fin de 8C048F80), non compilable seul.
- Non tentées (usage) : 8C0477B8 `take_physical_damage` (1 190), 8C047E80 `receive_attack`
  (3 276), 8C048F80 `receive_player_attack` (4 566).

## permute.py

Cinq lancements (`--jobs 2 --max-minutes 3`) : 8C01B484 (6 → 6), 8C043774 (25 → 14, puis 14 → 14),
8C02525C (20 → 20), 8C021164 (246 → 230, non retenu). Aucune correspondance.

## Patterns (docs/45)

P8.1560 à P8.1568 ajoutés ; P8.1523 corrigé (levé, preuve 8C0156D0).

## Points à vérifier par l'agent principal

- `symbols/proofs.csv` non mis à jour (consigne) : nouvelles `@confirms` 8C0156D0 ; 8C022718,
  8C0249FC, 8C026B18, 8C028494, 8C028860, 8C02C390 ; 8C043D18, 8C04555C.
- Signatures nouvelles par preuve (à contrôler par `check_types`) : `char_file_clamp_stats` prend
  `signed char *` (TAdVmuSaveCheck déclare `void *`) ; `player_data_6x70_fill(TObjPlayer *,
  SpawnData *)` (TLobby : `void *`) ; `entity_compute_derived_stats` a 6 paramètres typés.
- `local_player_refresh_warp_lock` (8C02C1D4) est appelée avec `p` par 8C021164 (P8.1568) : la
  signature sans paramètre reste celle de sa définition.
- TObjPlayer +0x19C/+0x19E deviennent `short` ; `get_player_max_stats` reste `unsigned short *`
  (cast local dans 8C022718).

## Auto-contrôle (graine 2026)

20 éléments tirés parmi 30 (statut MATCH/near de chaque fonction, champs et types nouveaux,
`@confirms`, pragmas, compte des fichiers), relus par script contre les sources et `mw_compare` :
20/20 conformes.
