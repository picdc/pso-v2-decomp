# Phase 72, lot 3 : TObjTombstone, TBoss4Type2 (unités neuves) ; TPhotonLine, TWindowSubComCard

**Bilan** : 2 unités neuves ouvertes, **+114 fonctions** prouvées, aucune unité complétée.
TObjTombstone 4/90 → 81/90, TBoss4Type2 17/60 → 54/60. Les deux reprises (TPhotonLine,
TWindowSubComCard) ne sont **pas tentées** : l'usage est allé aux unités neuves (priorité de la
mission). Patterns P8.640 à P8.644 ; P7.10, P7.30 et P8.30 confirmés.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjTombstone (neuve) | 4/90 | +77 | 81/90 | `tests/mwshc/units/TObjTombstone.cpp` |
| TBoss4Type2 (neuve) | 17/60 | +37 | 54/60 | `tests/mwshc/units/TBoss4Type2.cpp` |
| TPhotonLine | 20/23 | 0 | 20/23 | non tentée |
| TWindowSubComCard | 32/34 | 0 | 32/34 | non tentée |

Les fonctions déjà prouvées ailleurs (création, destructeurs, souches vides, `tech_levels_clear`,
`sub6x96_handler`, `on_hit` de TBoss4Type2, création et destructeur de TBoss4Zanzo) ne sont pas
recopiées. Chaque fichier porte ses `@confirms` (une ligne par fonction prouvée ici). Les
quasi-correspondances restent dans le fichier, marquées `// near ADDR` au lieu de `@addr`.

## TObjTombstone (8C251A4C-8C253F68)

L'unité mêle la tombe du mode défi et la fin du module du mode défi.

- **Tombe** (TObjColli, vtable 8C288440, 0x268 octets) : chargement et libération du modèle
  (garde de mémoire basse dans une aide inline), `run_task`, `update` (fondu, P8.644),
  `check_players_near`, `distance_to_local_player`, `render`, `is_visible` (`? 1 : 0` après un
  `== 0`), `scene_ready`, `draw_stone`, `draw_text` (conversions non signées, couleurs en
  `unsigned long`, P8.644), `camera_project_if_in_front`, `other_player_near`, `is_hidden`
  (aide `cmode_active()`).
- **Taux et positions** : `cmode_grave_rates_reset`, `_positions_clear`, `_position_set`.
- **Techniques** (structure `TechState` : niveau maximal +0, cibles +0x20, niveaux +0x48) : douze
  fonctions, dont `get_technique_level` et `tech_levels_add_clamped` qui partagent une aide inline
  (P8.640).
- **Records et rangs** : `cmode_count_recorded_times`, `_get_record_time`, `_total_record_time`,
  `challenge_total_time`, `challenge_get_saved_rank`, `char_file_get_challenge_value_11dc`, titres
  et couleurs (aides inline, P8.640 ; `== 0`, P7.30), `count_set_bits`, conversions RGB555,
  `cmode_set_*` (difficulté, multiplicateur, étage, titre, surcharge de rang, rang), `cmode_check_*`,
  temps, menus de reprise, `qop_chl_*`, `cmode_reset_map_state`, options de téléportation, limite de
  temps (P7.10 : `if (v < 60 || v > 3600) return;` dans le bloc), commandes 6x7C (sauf deux), 6x8A,
  6x95, 6x97, 6x9D.
- **Structures** : `CModeDeath` (0x48) recopié en +0xF8 ; `CModeStage` 8C346BE0 et
  `CModeRecordData` repris de `units/TChallenge.cpp` ; `CharFilePart2` avec le record en +0x11C4 ;
  paquets `SubHdr` + champs. Les chaînes de l'unité sont lues par `tombstone_strings + k`
  (8C347F98, comme `challenge_strings` de TChallenge.cpp, P1.7).

### Impasses (gardées en `near`)

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C251B5C | constructeur | 6 octets (r4/r5 échangés à la lecture de `texlist`) | `return` anticipé (gardé) ; permute.py : correspondance **seulement** sous `#pragma opt_propagation off` avec une temporaire (`void *t = ...; texlist = t;`) ; la même temporaire sans pragma : 6 octets (P8.326) |
| 8C251E78 | `drop_item` | `mov #-1,r0 ; add r0,r4` pour `count - 1` | `(c - 1) * 0x2000 / 2`, `<< 13`, `+ -1`, `* 8192`, `* 0x10000 / 8`, `c * 0x2000 - 0x2000` : tous `add #-1` |
| 8C252058 | `build_text_lines` | 29 octets (permute.py) | blocs à locale `line` (réglé), tableaux `name`/`fmt` dans l'ordre (réglé), `!(month > 12)` (réglé) ; extraction de la date : `signed char mon`, `!= 0` ; l'image fait `shlr8` avant `shlr16` et `exts.b` en place |
| 8C252A1C | `cmode_grave_rates_set` | 113 octets | forme Ghidra, locales et somme avant les tests (`return` séparés, ou `if` imbriqués) : la somme est bien calculée avant les tests, mais l'ordre fr1..fr4 et la sortie `bf ; rts` diffèrent ; permute.py : 77 octets au mieux |
| 8C253328 | `challenge_min_cleared_stage_count` | 83 octets | aide inline de comptage (pointeur `CModeRecordData *`) ; l'image relit `active` par le pointeur, mwshc partage la lecture |
| 8C2536D8 | `cmode_get_award_rank` | 18 octets | `saved_record()->flags` (réglé), `CModeRankEntry` (réglé en partie) ; l'adresse est calculée `base + i*28` puis `+0x220` |
| 8C253B88 | `cmode_share_local_record_6x7C` | 151 octets | aide inline d'envoi ; mwshc garde `challenge_mode_ctrl` dans r0 au lieu de le relire après la copie |
| 8C253C5C | `sub6x7C_handler` | 37 octets (r13/r14) | `id` et une copie de `cmd` déclarés en tête |

**Non tentée** : `cmode_apply_char_template` 8C252DE4 (528 octets : fichier de personnage
`CharFilePart1` de 0x41C octets sur la pile, 30 objets d'inventaire, deux palettes).

## TBoss4Type2 (8C1B1078-8C1B37E8)

Deuxième forme de Dark Falz (TObjEnemy, vtable 8C28015C, 0x474 octets) et son image rémanente
TBoss4Zanzo (TObject, 0x50 octets).

- Prouvées : destructeur, `on_death`, `draw_body`, `advance_anim_frame` (`switch` du mode),
  `scroll_textures` (`switch`), `set_action` (pointeurs de méthode `enter`), `recv_actions_6x19`
  (P8.643), `cell_to_position`, `pick_target_position`, `pick_action_in_range`, `choose_attack`,
  `choose_next_action`, `update_spawn_bishi`, les états `appear`, `wait_next`, `dead`, `move`
  (sauf `update_move`), `earthquake`, `beam` (`enter_beam`, P8.641), `tenchu` (entrée),
  `md_stop1..4`, `md_recover` et `update_recover` ; TBoss4Zanzo : constructeur, `run_task`, `render` ;
  `TBoss4Type2_tenchu_place_strikes`.
- Emballage des actions pour `send_dark_falz_actions` : trois aides inline (P8.642).
- Table d'états `tBoss4Type2_states` 8C331D20 : `{f_00, anim, enter, host, update}` (44 octets).
  La classe doit déclarer constructeur et destructeur, sinon mwshc refuse la définition (erreur
  10000:114 en fin de classe) ; le `typedef` du pointeur de méthode suit la classe.
- Tables : modèles `boss4_type2_part_models` 8C331FB4, animations 8C331FBC (16 octets :
  mode, suivante, deux mouvements), probabilités et identifiants d'attaque 8C3320C0, 8C3320D0,
  8C3320E0, 8C3320EC (quatre symboles distincts : l'image charge chaque adresse par son littéral),
  décalages des Bishi 8C3320F8.

### Impasses

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C1B195C | `draw_model` | registre constant : l'image garde 0x3D8 (`anim_frame`) en r8, mwshc garde 0x430 (`motions`) | `switch (i)` (réglé le saut `bt ; bra`) ; permute.py : 197 octets au mieux |
| 8C1B2600 | `update_move` | 4 octets (`fmul` et `add r1,r0` permutés) | appel d'`angle_diff_s16` dans l'expression (permute.py, réglé) ; `0.5f * (...)`, temporaire `c`, ternaire, locale `w` |

**Non tentées** (taille) : constructeur 8C1B10DC (776), `run_task` 8C1B15C8 (470), `update_beam`
8C1B2A98 (978), `update_tenchu_furu` 8C1B2FE4 (594).

## Reprises non tentées

- TPhotonLine : 8C168A54 (5 octets, 3 575 essais de permute.py en phase 71), 8C168D64 (1 082) et
  8C169254 (672) : rien de neuf à essayer à faible coût.
- TWindowSubComCard : 8C1D49F4 n'a correspondu que sous pragma en phase 71 (docs/174-units-68-lot3.md) ;
  8C1D2C04 fait 3 418 octets.

## Patterns versés dans docs/45

- **P8.640** fonction appelée par `jsr` et dépliée ailleurs dans le même fichier : aide
  `static inline` et enveloppe (sans pragma, mwshc ne déplie pas une fonction ordinaire définie
  plus haut).
- **P8.641** `x - k == 0` donne `add #-k ; tst`.
- **P8.642** aide inline : champ lu dans l'aide contre paramètre évalué à l'appel.
- **P8.643** `if ((m = e) == k)` teste le registre écrit ; `long >> 16` donne `shlr16 ; exts.w`.
- **P8.644** incrément borné par pointeur (`float *p = &f; v = *p + c; *p = v;`).
- Confirmés : P7.30 (`p == 0` garde le `return` en tête : 8C253304, 8C2532B4, 8C2532D0, 8C253214,
  8C2530D0, 8C252398), P7.10 (`if (a || b) return;` dans un bloc : 8C253AD8, 8C253D98, 8C253E04,
  8C253EE4, 8C253F28, 8C1B1CB0), P8.30 (premier tableau ou vecteur déclaré à l'adresse la plus haute :
  8C2528CC, 8C2527D8, 8C252058, 8C1B1DEC).

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C252058 | 217 → 29 octets (3 000 essais), rien |
| 8C1B1CB0 | 83 → 1 octet ; la forme sans cast a mis sur la voie de P8.643 (correspondance trouvée à la main) |
| 8C1B195C | 274 → 197 octets, rien |
| 8C2524DC | **MATCH** en 48 essais : `s = lines[j];` avant `cur = scr;` (intégré, forme ordinaire) |
| 8C251B5C | MATCH en 580 essais **sous `#pragma opt_propagation off`** : non retenu (P8.326) |
| 8C1B2600 | 5 → 4 octets (appel dans l'expression, intégré) |
| 8C252A1C | 113 → 77 octets (3 001 essais), rien |

## Points à vérifier par l'agent principal

- Ordre des fichiers : ordre des adresses partout ; les aides inline sont définies avant leurs
  appelants (P8.640, P8.642). `TObjTombstone_scene_ready` et `send_challenge_time_6x95` sont déclarées
  avant usage.
- Noms : méthodes C++ pour les fonctions `TObjTombstone_*` et `TBoss4Type2_*` (`this` de la classe) ;
  fonctions C sous leur nom de `function-names.csv`. `udp_socket_registry` (8C2ED920) sert ici de
  borne de temps du mode défi (`cmode_get_time_record`) : le nom de globals.csv paraît faux, garde
  le nom existant et note-le.
- `tombstone_strings` (8C347F98) est le début des chaînes de l'unité ; les tables 8C347F00 (mois)
  et 8C347F34 (suffixes) pointent dedans.
- Deux `@sym` nouveaux à vérifier contre globals.csv : `type2_attack_probs_low_hp` 8C3320C0 et
  voisins (sous-tables de `TBoss4Type2_attack_position_table`), `type2_bishi_offsets` 8C3320F8.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 114 (`random.seed(2026)`, `random.sample`) : 8C252AC0, 8C2532D0,
8C253AA8, 8C253AD8, 8C1B1BD0, 8C1B366C, 8C2529C8, 8C1B37E0, 8C252D94, 8C253F28, 8C1B1824, 8C253DCC,
8C253744, 8C1B291C, 8C253E78, 8C253D98, 8C1B3408, 8C1B24F0, 8C1B28B8, 8C1B2898. Pour chacune :
`MATCH` dans `mw_compare.py`, nom de l'`@addr` conforme au nom de l'export (`function-names.csv`, ou
nom `USER_DEFINED` des gestionnaires 6x, ou `TBoss4Zanzo_ctor`), corps relu contre la décompilation.
Résultat : **20/20** conformes.

## Usage

Environ 220 appels d'outils pour 114 fonctions (≈ 2 appels par fonction). Les petites fonctions du
mode défi passent souvent du premier coup ; les écarts restants sont des registres (P8.406) ou des
formes de branchement (P7.10, P7.30).
