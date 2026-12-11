# 31 — Joueurs : classe `TObjPlayer`, statistiques, phases, déplacement, mort

Lot 3 de la phase 138 (US3). Vue d'ensemble du jeu : [30-jeu.md](30-jeu.md). Combat (dégâts,
précision, techniques, photon blast) : [34-combat.md](34-combat.md). Inventaire et objets :
[33-objets.md](33-objets.md). Synchronisation réseau (sous-commandes 6x) : lot 2,
[20-reseau.md](20-reseau.md) ; ici on ne cite que les fonctions d'envoi et de réception
propres au joueur.

## Rôle

Un joueur est un objet `TObjPlayer` de 0xC7C octets, pris sur le tas des objets et accroché
sous le nœud de tâches `tl_03`. Le même code sert au joueur local, aux joueurs distants, aux
PNJ de quête qui jouent un joueur et au joueur de la cinématique de fin. Une seule valeur les
distingue : `player_type` (+0x308). Chaque image, la tâche appelle `run_task` (slot 1), qui fait
tourner une machine de **phases** (debout, marche, course, coups, technique, touché, mort…).
Chaque phase reçoit des **événements** numérotés (entrée, mise à jour, entrée manette, sortie…).
Le joueur local lit la manette et envoie des sous-commandes 6x ; un joueur distant ne lit
rien et suit les sous-commandes reçues.

Les deux unités clés sont prouvées à l'octet presque en entier :

- `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` : unité 8C01E5C0-8C02CC58 (419 fonctions ; 346
  prouvées dans ce fichier, la plupart des autres dans `tests/mwshc/families_p9.cpp`,
  `tests/mwshc/player_o2.cpp`, `tests/mwshc/player_handlers.cpp`). Les trois constructeurs
  (8C01E920, 8C01EF50, 8C01F4F0) sont des `near` : 28 octets d'écart, non prouvés.
- `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` : les 23 phases du joueur (8C1E92F4 à
  8C1F17DC), malgré le nom de l'unité.

Pseudo-C : `build/src/game/units/TObjPlayer.c`, `build/src/game/units/TObjWarpBoss_8C1E7C88.c`.

Attention : les noms des fonctions de ces unités sont souvent `probable` ou `speculative` dans
`symbols/function-names.csv`, même quand le corps est prouvé. Le corps fait foi ; le nom est
une lecture.

## Schéma d'appel

```
création
  TLobby_create_local_player 8C019A38 / sub6x69 (PNJ) / game_mode_offline_init
    └─ TObjPlayer_create 8C01E790 (id, type, données du personnage)
         ├─ CHECK low_ram_guard (8C004000..8C007FFF tout à 0, sinon boucle infinie)
         ├─ obj_heap->heap_alloc(0xC7C)
         └─ TObjPlayer_ctor 8C01E920 (near)
              ├─ TObjAction_ctor 8C043774 (→ TObjMotion → TObjColli → TObjBase → TObject)
              ├─ TObjPlayer_set_body_type_and_register 8C021638 : player_type, player_array[id]
              ├─ init_visual_config, init_stats_block, TLockOnCursor_create, init_motion_state,
              │  bind_pad, init_technique_levels, init_action_palette, init_inventory, ...
  sous-commande 6x70 (joueur déjà présent) → TObjPlayer_create_from_6x70 8C01E814 → ctor2

chaque image (tâche, slot 1 de la vtable 8C26C83C)
  TObjPlayer_update 8C0216F4
    ├─ TObjPlayer_dispatch_phase_events 8C0221AC
    │    local (type 1)  : événements 7 (interruptions), 2 (manette), 3 (mise à jour locale)
    │    distant (type 2): événement 8 (mise à jour distante) ou phase 22 hors zone
    │    PNJ (3) / 6     : événements 7 puis 3
    ├─ player_update_local_hold, player_record_position_history
    ├─ TObjPlayer_update_subsystems 8C0248BC : slots 52, 44..51 (états), invincibilité,
    │                                         current_hp <= 0 → entity_flags |= 0xA00
    ├─ player_phase_dispatch 8C1E92F4 (phase courante, événement 1 = mise à jour)
    ├─ TObjMotion_advance_motion 8C01C5F0
    └─ collisions : entity_collide_with_enemies / objects / players selon player_type

changement de phase
  player_phase_dispatch(p, nouvelle, 5)  → gestionnaire « envoi » (sous-commande 6x3E..6x58)
     └─ ..._enter : player_phase_dispatch(p, ancienne, 6) (sortie) puis player_set_phase 8C021F88
```

## Hiérarchie de classes

Source : `symbols/class-hierarchy.csv`, en-tête de `build/src/game/units/TObjPlayer.c`,
`docs/05-class-hierarchy.md` (preuve du nom, `8C2EEF50` → chaîne « TObjPlayer »).

| Vtable | Classe | Constructeur | Destructeur | Niveau |
|---|---|---|---|---|
| 8C26CAA4 | TObject (racine) | 8C0330E4 `TObject_ctor` | 8C03311C | probable |
| 8C26C7FC | TObjBase | 8C01D1EC `TObjBase_ctor` | 8C01D2B0 | probable |
| 8C26D6EC | TObjColli | 8C052214 `TObjColli_ctor` | — | probable |
| 8C26C7B8 | TObjMotion | 8C01C488 `TObjMotion_ctor` | — | probable |
| 8C26D23C | TObjAction (base commune joueurs et ennemis) | 8C043774 `TObjAction_ctor` | 8C043A3C | probable |
| 8C26C83C | `TObjPlayer` (87 slots) | 8C01E920 `TObjPlayer_ctor`, 8C01EF50 `TObjPlayer_ctor2`, 8C01F4F0 `TObjPlayer_ctor3` | 8C01FA18 `TObjPlayer_dtor` | certain |
| 8C283BE0 | `TObjPlayerEnding` (fille de TObjPlayer) | 8C21F124 `TObjPlayerEnding_ctor` | 8C21F664 | probable |

Classes satellites (toutes filles directes de TObject, sauf mention) :

| Vtable | Classe | Rôle | Fichier | Niveau |
|---|---|---|---|---|
| 8C275078 | `TNpcPlayer` | IA d'un PNJ de quête qui pilote un TObjPlayer (type 3) ; ctor 8C10C220 `TNpcPlayer_ctor` | `tests/mwshc/units/TNpcPlayer.cpp` | prouvé (corps) |
| 8C27505C | `TNpcPlayerCtrl` | contrôleur des PNJ ; ctor 8C110BA8 `TNpcPlayerCtrl_ctor` | `build/src/game/units/TNpcPlayer.c` | probable |
| 8C27B6C8 | `TPlyItem` | inventaire du joueur (+0xBC8) ; ctor 8C16A440 `TPlyItem_ctor` ; voir [33-objets.md](33-objets.md) | `tests/mwshc/units/TPlyItem.cpp` | prouvé (corps) |
| 8C270750 | `TObjPlayerSet` (fille de TObjBase) | point d'apparition posé par la carte ; créé par 8C08A784 `TObjPlayerSet_create` | `tests/mwshc/units/TObjPlayerSet.cpp` | prouvé |
| 8C272C14 | `TLockOnCursor` | curseur de verrouillage (+0x3B8) ; ctor 8C0D8FA4 | `build/src/game/units/TObjPlayer.c` | certain |
| 8C288200 | `TPlayerBattleCtrl` | déroulé d'une partie en mode bataille ; ctor 8C24D96C `TPlayerBattleCtrl_ctor` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` | prouvé |
| 8C28CD74 | `TPlayerSonar` | sonar du mode bataille ; créé par 8C261FB4 `player_sonar_create` | `build/src/game/units/TPlayerSonar.c` | probable |
| 8C27126C | `TPlayerReviveEff` | effet de réanimation ; ctor 8C0AC484 `TPlayerReviveEff_ctor` | `build/src/game/units/TObjPlayer.c` | probable |
| 8C271CB4 | `TScreenFadeHalf` | tâche de mort locale (+0x508), ctor 8C0C4F10 `TScreenFadeHalf_ctor` | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` | prouvé (appel) |
| 8C26CE14 / 8C26CE30 | `TPlyOnCountOver` / `TPlyOnCreated` | petites tâches de rappel | `build/src/game/units/TPlyOnCountOver.c` | probable |
| 8C27FC10 | `TObjEvtPlayer` (fille de 8C26D6EC) | objet d'événement lié au joueur ; unité prouvée (`tests/mwshc/units/vt8C27FBF4.cpp`) | `build/src/game/units/TObjEvtPlayer.c` | probable (rôle) |
| 8C271178 | `TCameraModePlayer` | caméra qui suit le joueur ; ctor 8C0A5E34 `TCameraModePlayer_ctor` | `build/src/game/units/TCameraModePlayer.c` | probable |

## Le champ `player_type` (+0x308) : local, distant, PNJ

`TObjPlayer_set_body_type_and_register` 8C021638 (prouvé) traduit le « type de création »
(`player_kind`, +0x388) en `player_type` :

| Type de création (2e argument de 8C01E790 `TObjPlayer_create`) | `player_type` | Qui | Appelant (exemple) |
|---|---|---|---|
| 0..3 | 1 | joueur local (le type sert aussi de port de manette, `pad_port` = type & 3) | 8C019A38 `TLobby_create_local_player` |
| 4 | 2 | joueur distant (ou PNJ piloté par un autre client) | lobby, 6x70, 8C110984 `sub6x69_handler` |
| 5 | 3 | PNJ de quête piloté par ce client (`TNpcPlayer`) | 8C110984 `sub6x69_handler` |
| 6 | 6 | inconnu (aucun appelant trouvé) | — |
| 7 | 7 | joueur de la fin (`TObjPlayerEnding`, ctor3) | 8C21F124 `TObjPlayerEnding_ctor` |

Niveau : prouvé pour la traduction (8C021638) ; analyse certaine pour les appelants
(`build/src/game/units/TLobby.c`, `build/src/game/units/TNpcPlayer.c`).

Conséquences, toutes lues dans le code prouvé :

- Les envois de sous-commandes testent `!p || player_type != 2` (aide `is_state2` de
  `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`) : un joueur distant n'émet jamais.
- 8C0221AC `TObjPlayer_dispatch_phase_events` choisit les événements selon le type (schéma).
- 8C0216F4 `TObjPlayer_update` : le type 1 et le type 3 testent les collisions avec ennemis et
  objets ; le type 2 met seulement ses sphères à jour ; en mode PK (+0x7B0), joueurs entre eux.
- 8C02C368 `TObjPlayer_take_physical_damage` (slot 24) rend 0 pour un type 2 : les dégâts d'un
  joueur distant sont calculés chez lui (`tests/mwshc/player_o2.cpp`, prouvé).
- 8C023950 `player_drop_items_on_death` ne fait rien pour les types 3 et 6.

**Joueur local.** `local_slot` 8C428D48 `local_slot` (certain) contient l'identifiant du client
local. Le joueur local est `player_array[local_slot]` (aide en ligne `local_player()` de
`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`). Beaucoup de fonctions `local_player_*`
(8C029228 `local_player_disable_actions`, 8C0293A8 `local_player_disable_warp`…) agissent sur
lui seul.

**Tableau des joueurs.** 8C42D92C `player_array` (12 pointeurs, certain). Indice = identifiant
de client (0..3 en partie, jusqu'à 11 au lobby). Écrit par 8C021F20 `TObjPlayer_register`
(détruit l'ancien occupant de la case, puis insère dans la liste d'entités) et effacé par
8C0216C0 `TObjPlayer_unregister`. Lu par 8C021EF8 `get_player_by_id` (rend 0 si id = 0xFFFF ou
>= 12 ; prouvé dans `tests/mwshc/player_handlers.cpp`) et par 8C02A94C `player_array_for_each`.
Les parcours « tous les joueurs » des phases de groupe (8C027998 `sub6x32_handler`,
8C02473C `all_players_force_interaction_phase`) bouclent sur les 4 premières cases.
8C0A4DDC `all_players_hide` et 8C0A4E14 `all_players_show` (prouvés,
`tests/mwshc/units/all_players.cpp`) cachent et montrent les joueurs pendant les cinématiques.

## Fonctions clés

### Création, destruction, enregistrement

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C01E790 | `TObjPlayer_create` | contrôle `low_ram_guard`, décode les objets v2, alloue 0xC7C, ctor | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C01E814 | `TObjPlayer_create_from_6x70` | idem depuis le bloc 6x70 d'un joueur déjà en jeu (ctor2) | idem | prouvé |
| 8C01E888 | `player_find_spawn_set` | cherche le `TObjPlayerSet` (sous `tl_06`) d'id donné et de genre 0/1 selon le type de transition | idem | prouvé |
| 8C01E920 | `TObjPlayer_ctor` | ctor depuis les données du personnage (fichier ou lobby) | idem (`near`, 28 octets) | analyse certaine |
| 8C01EF50 | `TObjPlayer_ctor2` | ctor depuis 6x70 (type 4 forcé) | idem (`near`) | analyse certaine |
| 8C01F4F0 | `TObjPlayer_ctor3` | ctor sans inventaire, type 7 (fin du jeu) | idem (`near`) | analyse certaine |
| 8C01FA18 | `TObjPlayer_dtor` | destructeur (slot 0) | idem | prouvé |
| 8C021638 | `TObjPlayer_set_body_type_and_register` | `player_kind`, `player_type`, sphère de collision, `TObjPlayer_register` | idem | prouvé |
| 8C021F20 | `TObjPlayer_register` | `player_array[client_id] = p`, insertion dans la liste d'entités | idem | prouvé |
| 8C0216C0 | `TObjPlayer_unregister` | retire sphères, entité et case du tableau | idem | prouvé |
| 8C021164 | `TObjPlayer_reset` | slot 7 : remet base, collision, motion, action ; table de motions ; position ; étage | idem | prouvé |
| 8C02B8F8 | `players_recreate_from_saved_data` | recrée les joueurs après un rechargement | idem | prouvé |

Ordre du constructeur 8C01E920 (lu dans la source `near`) : `TObjPlayer_init_default_fields`
8C020300, `client_id`, 8C021638, `TObjPlayer_init_visual_config` 8C01FB04 (données +0x370),
bonus PV/PT (octets 1 et 2), `TObjPlayer_init_stats_block` 8C01FF68 (données +0x34C),
`TLockOnCursor_create` 8C020D1C, `TObjPlayer_init_motion_state` 8C01FBE8,
`TObjPlayer_bind_pad` 8C01FEEC, `TObjPlayer_init_technique_levels` 8C02013C,
`TObjPlayer_init_action_palette` 8C020DBC (données +0x3C0), `TObjPlayer_init_inventory`
8C01FD90 (données +4, nombre en +0), `TObjPlayer_init_floor` 8C0200EC,
`TObjPlayer_init_appear_ctrl` 8C020258, `TObjPlayer_init_status` 8C020E38,
`TObjPlayer_unpack_flags_from_inventory_spare_bytes` 8C021054, `my_guild_card_init` 8C1DCCB4.

### Boucle par image et phases

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C0216F4 | `TObjPlayer_update` | slot 1 (`run_task`) : ordre décrit dans le schéma | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C021840 | `TObjPlayer_render` | slot 2 : corps, pièces jointes, objets équipés | idem | prouvé |
| 8C0221AC | `TObjPlayer_dispatch_phase_events` | événements 7, 2, 3 (local) ou 8 (distant) | idem | prouvé |
| 8C0248BC | `TObjPlayer_update_subsystems` | apparition, salle, slots 52 et 44..51, invincibilité, mort si PV <= 0 | idem | prouvé |
| 8C1E92F4 | `player_phase_dispatch` | `switch (phase)` vers les 23 gestionnaires | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` | prouvé |
| 8C021F88 | `player_set_phase` | `last_phase = phase ; phase = n ; motion_index = m ; phase_mask = 1 << n` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C022034 | `player_request_phase` | demande différée (refusée si `phase_mask & 0x1E000`) ; pose `entity_flags` 0x10000 | idem | prouvé |
| 8C0220DC | `player_check_interrupt_phases` | gel → 19 ; touché (0x200) → 13 ou 14 (0x400) ; bouclier → 10 ; demande → `requested_phase` | idem | prouvé |
| 8C021FCC | `player_request_interaction_phase` | variante pour les interactions | idem | prouvé |
| 8C02A9F8 | `player_get_motion_for_phase` | motion d'une phase selon le type d'arme | idem | prouvé |

### Statistiques, niveau, expérience

Domaine patché dans 22 dumps (docs/84) : tout ce qui suit vient du code prouvé, pas des dumps.

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C01FF68 | `TObjPlayer_init_stats_block` | copie un `PlayerStats` (0x24) en +0xC00, `stats` (+0x184) = &+0xC00, classe, race, attribut, données d'attaque et de résistance, `entity_compute_derived_stats` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C020098 | `TObjPlayer_load_stats_from_data` | version 6x70 : bonus, stats (mots +0x8C), PV courants (mot 0x11) | idem | prouvé |
| 8C043D18 | `entity_compute_derived_stats` | PV/PT max et stats courantes depuis la base et les facteurs de classe | `tests/mwshc/units/TObjAction_8C043774.cpp` | prouvé (corps) |
| 8C0249FC | `player_check_level_up` | joueur local en terrain : si `exp >= exp(niveau + 1)`, retire les bonus des 13 objets équipés, applique, remet, fenêtre, envoie 6x30 | idem | prouvé |
| 8C024C88 | `player_apply_level_ups` | boucle tant que `delta.exp <= exp` ; ajoute ATP, MST, EVP, HP, DFP, ATA ; niveau borné à 199 | idem | prouvé |
| 8C025178 | `class_stats_add_level_gains` | stats d'une classe à un niveau (base + deltas, plafonnés au max de classe) | idem | prouvé |
| 8C02525C | `player_recompute_stats_for_level` | recalcule les stats pour un niveau (déséquipe puis rééquipe) | idem | prouvé |
| 8C025570 | `TObjPlayer_recalc_stats` | slot 80 | idem | prouvé |
| 8C0255FC | `player_add_stat_atp` | ajout plafonné (famille 8C0255FC..8C025730 : atp, dfp, hp, mst, ata, evp, lck) | idem | prouvé |
| 8C02B258 | `TObjPlayer_add_exp` | slot 15 : seulement en terrain ; `exp += n` plafonné à 8C1A7808 `player_get_max_level_exp` | idem | prouvé |
| 8C04AC84 | `TObjAction_add_exp` | version de base du slot 15 (plafond 99 999 999) | `tests/mwshc/units/TObjAction_8C043774.cpp` | prouvé (corps) |
| 8C012884 | `enemy_award_experience` | appelant du slot 15 à la mort d'un ennemi ; voir [32-ennemis.md](32-ennemis.md) | `tests/mwshc/units/TObjAction_8C012008.cpp` | prouvé (corps) |
| 8C029B8C | `player_get_exp_for_next_level` | `class_get_exp_for_level(classe, niveau + 1)` | idem | prouvé |
| 8C1A7764 | `player_get_level_delta` | `player_level_deltas_ptrs[classe] + niveau` (entrées de 12 octets) | `tests/mwshc/units/unit_8C1A7764.cpp` | prouvé |
| 8C1A77C8 | `class_get_exp_for_level` | expérience cumulée requise | idem | prouvé |
| 8C1A76FC | `player_get_base_stats` | stats de base de la classe | `tests/mwshc/units/player_get.cpp` | prouvé |
| 8C1A76B4 | `class_get_max_stats` | stats maximales de la classe | idem | prouvé |
| 8C02C390 | `player_clamp_stats_to_class_max` | borne au max de classe avant sauvegarde ; pose un bit de triche (+0x3B0 bit 0x20) | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C024E5C | `sub6x30_handler` | niveau reçu d'un joueur distant | idem | prouvé |
| 8C029A48 | `player_get_display_stats` | stats affichées (fenêtres) | idem | prouvé |

### États (poison, paralysie, gel…) et PV

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C029CF0 | `player_add_status_effect` | type d'attaque → slot 53..61 (poison 15, paralysie 16, lenteur 17, confusion 18, gel 2, choc 3, etc.) | prouvé |
| 8C029E24 | `player_remove_status_effect` | inverse | prouvé |
| 8C029FEC | `TObjPlayer_update_poison` | slot 44 (et 45..51 : paralysie, lenteur, confusion, gel, choc, attaque, défense) | prouvé (`tests/mwshc/families_p13_reps.cpp`) |
| 8C029FC8 | `player_is_frozen` | test du gel (phase 19) | prouvé |
| 8C02A194 | `player_send_status_flag_changes` | XOR `entity_flags` / +0x368 ; envoie 6x0C..6x0E | prouvé |
| 8C02A5A8 | `player_send_change_hp` | envoie 6x2F (sauf joueur distant) | prouvé |
| 8C02A624 | `sub6x2F_handler` | applique un changement de PV reçu | prouvé |
| 8C04AB34 | `entity_set_hp_clamped` | PV bornés au max (`tests/mwshc/units/TObjAction_8C043774.cpp`) | prouvé |

Preuve : `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` sauf mention.

### Déplacement, sol, collisions, manette

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C01FEEC | `TObjPlayer_bind_pad` | local : `pad_port = type & 3`, `pad_state = &pad_system.pads[port]` (pas 0x3C) ; sinon 0 | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C1E9568 | `player_phase_stand_handle_input` | stick > 0.1 → marche (phase 2) ; geste du clavier du lobby → phase 23 | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` | prouvé |
| 8C1EA434 | `player_phase_run_handle_input` | stick < 0.5 ou drapeau 0x100000 → marche, sinon course (phase 4) | idem | prouvé |
| 8C1EA168 | `player_compute_walk_velocity` | vitesse = échelle de motion × sin/cos de l'angle voulu ; 8C025C50 `player_displace_with_collision` | idem | prouvé |
| 8C1EA974 | `player_compute_run_velocity` | idem pour la course | idem | prouvé |
| 8C03B888 | `player_get_run_motion_speed` | vitesse de course = `player_scale_motion_speed` (8C03B7F8) | `tests/mwshc/units/player_get_run_motion_speed.cpp` | prouvé |
| 8C03B870 | `player_get_walk_motion_speed` | vitesse de marche | `tests/mwshc/units/unit_8C03B7F8.cpp` | prouvé |
| 8C025A44 | `player_move_with_collision` | avance de `velocity` si : pas de masque 0x3800000, dans la zone de maintien, sol trouvé, pas de mur (`csnVector`, masque 0x28A0) ; rend 0..4 | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C025C50 | `player_displace_with_collision` | variante avec glissement | idem | prouvé |
| 8C0245A4 | `TObjPlayer_snap_to_floor` | slot 18 | idem | prouvé |
| 8C0245B4 | `TObjPlayer_snap_point_to_floor` | slot 19 : `csnVectorUnder` (masque 0x55) ; drapeaux eau 0x800 / herbe 0x1000 pour les pas | idem | prouvé |
| 8C024840 | `player_record_position_history` | 16 positions x/z en anneau (+0x62C, +0x630) | idem | prouvé |
| 8C026E7C | `TObjPlayer_update_facing_and_palette` | vecteur avant (+0x3A4) depuis `angle_y` | idem | prouvé |
| 8C029B3C | `player_confuse_input_angle` | inverse l'angle du stick en confusion | idem | prouvé |
| 8C02718C | `player_update_local_hold` | maintien imposé (6x2C/6x2D) | idem | prouvé |
| 8C1E98E4 | `sub6x3F_handler` | position et angle d'un joueur distant | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` | prouvé |
| 8C1E9E1C | `sub6x40_handler` | marche vers un point (distant) : remplit +0x398..+0x3A0 et +0x570 | idem | prouvé |

### Animation (motions)

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C01E648 | `load_player_motion_data` | charge « PlyMotionData » (PR2/PR3) dans `player_motion_data` ; remet `battle_mode` et `return_city_window` | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C01FBE8 | `TObjPlayer_init_motion_state` | `node_matrices = player_motion_buffers[client_id]` ; genre du corps ; table de motions | idem | prouvé |
| 8C01C908 | `TObjMotion_set_motion_table` | installe table, données et motion de départ | `tests/mwshc/units/TObjMotion.cpp` | prouvé (corps) |
| 8C01C9E8 | `TObjMotion_change_motion` | change de motion | `tests/mwshc/units/TObjMotion.cpp` | prouvé (corps) |
| 8C01C5F0 | `TObjMotion_advance_motion` | avance l'image de motion (appelé par 8C0216F4) | idem | prouvé (corps) |
| 8C1E9AA4 | `player_get_stand_motion` | motion debout | `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` | prouvé (nom spéculatif) |
| 8C1EA254 | `player_get_move_motion` | marche ou course selon le bit 8 de +0x570 | idem | prouvé (nom spéculatif) |
| 8C02A9F8 | `player_get_motion_for_phase` | rangée de motions par phase, colonne = `weapon_motion_type` (0..14) | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |
| 8C02AE70 | `player_update_node_matrices` | matrices de nœuds de l'image courante | idem | prouvé |
| 8C0258B0 | `player_motion_root_step_velocity` | vitesse tirée de la piste de position de la motion | `build/src/game/units/TObjPlayer.c` | probable (non prouvé) |
| 8C028738 | `player_play_footstep_se` | son de pas selon le sol | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` | prouvé |

### Mort et réanimation

Domaine patché dans les dumps ; chaîne entièrement lue dans le code prouvé.

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C0248BC | `TObjPlayer_update_subsystems` | `current_hp <= 0` → `entity_flags |= 0xA00` (0x800 mort, 0x200 touché) | prouvé |
| 8C0220DC | `player_check_interrupt_phases` | 0x200 → phase 13 (touché léger) ou 14 (lourd, si 0x400) | prouvé |
| 8C1EEC94 | `player_phase_major_hit_local_update` | fin de motion et 0x800 → `player_phase_dispatch(p, 15, 5)` (idem 8C1EE884, 8C1EE1C8) | prouvé |
| 8C1EF2F0 | `player_die_and_send_6x89_6x4D` | local : ferme la fenêtre de retour, vide le PB, `death_flags |= 2` sans poupée ; lâche les objets ; envoie 6x89 (tueur) et 6x4D | prouvé |
| 8C1EF4EC | `player_phase_death_enter` | sortie de l'ancienne phase, `player_mark_dead`, vitesse 0 | prouvé |
| 8C1EF6B8 | `player_mark_dead` | `entity_flags |= 0x800`, PV 0, slot 64, invincibilité 0 | prouvé |
| 8C1EF724 | `player_death_create_local_task` | joueur local : `TScreenFadeHalf` qui rappellera `LocalPlayer_death_update` (+0x508) | prouvé |
| 8C023950 | `player_drop_items_on_death` | armes équipées (sauf « pas de lâcher », 6x81) et meseta (+0x20 des stats) dans la file de lâcher | prouvé |
| 8C029528 | `LocalPlayer_death_update` | après le fondu : poupée de fuite ; bataille (réapparition, gain de niveau) ; défi ; quête (retour à la ville) ; sinon fenêtre « retour à la ville » et 6x4E | prouvé |
| 8C02AD64 | `player_use_scape_doll` | cherche l'objet 03 09 (poupée) ; réanime et le détruit (6x29) | prouvé |
| 8C1EF868 | `send_6x4E_player_revivable` | « réanimable » | prouvé |
| 8C1EF9DC | `Player_state_enter_dead_A` | joueur distant ou reset : debout si vivant, sinon phase 15 et effet | prouvé |
| 8C1F12BC | `Player_state_enter_dead_B` | variante dans la phase « hors zone » | prouvé |
| 8C1EF454 | `sub6x4D_handler` | mort d'un joueur distant | prouvé |
| 8C1EF284 | `player_phase_death_local_update` | 0x800 effacé (réanimé) → phase 18 | prouvé |
| 8C02C984 | `TObjPlayer_revive` | slot 72 : efface 0x800 et rend les PV | prouvé |
| 8C02C998 | `player_revive_restore_hp` | PV et PT max ; **1 PV** en Ultime (`difficulty == 3`), hors quête, en terrain, hors bataille, sauf PNJ | prouvé |
| 8C027910 | `Player_revive` | PV, slot 7 (reset d'état), efface 0xE00 et le bit 0 de +0x350 | prouvé |
| 8C1EFEE4 | `player_revive_and_send_6x4F` | « réanimé » (6x4F) ; 6x39 si la jauge PB est pleine | prouvé |
| 8C027998 | `sub6x32_handler` | centre médical : réanime les PNJ (type 3) | prouvé |
| 8C1EF1A8 | `player_phase_death_handle_input` | bouton (bit 4) → 8C02947C `TWindowReturnCity_create` hors défi, bataille, fenêtre verrouillée | prouvé |

Preuves : `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp` (8C1E…, 8C1F…) et
`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` (8C02…).

### Fichier de personnage

Domaine patché dans les dumps ; disposition lue dans le constructeur et la sauvegarde.

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C027A38 | `char_file_init_new_character` | nouveau personnage : 5 objets de départ par classe (octet +0x3A1), stats, palette, techniques, langue | prouvé |
| 8C027B4C | `char_file_reset_stats` | stats de départ | prouvé |
| 8C027D54 | `char_file_store_local_player` | `char_file_part1_fill_from_local_player(char_file_part1)` | prouvé |
| 8C027D68 | `char_file_part1_fill_from_local_player` | remplit la partie 1 depuis le joueur local | prouvé |
| 8C027FF0 | `player_save_to_char_data` | écrit inventaire (objets équipés d'abord, bonus retirés), matériaux, stats bornées, apparence, palettes, techniques | prouvé |
| 8C028264 | `player_backup_char_data` | copie de secours | prouvé |
| 8C028494 | `char_file_clamp_stats` | bornes de sécurité | prouvé |

Preuve : `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`. L'écriture sur la VMU est du lot 1
(mémoire VMU, [10-moteur.md](10-moteur.md)).

Disposition des données du personnage (`char_file_part1`, et bloc passé à 8C01E790) :

| Offset | Taille | Contenu | Source |
|---|---|---|---|
| +0x000 | 1 | nombre d'objets d'inventaire | ctor 8C01E920, 8C027FF0 |
| +0x001 | 1 | matériaux PV (bonus HP) | ctor, 8C027FF0 |
| +0x002 | 1 | matériaux PT | idem |
| +0x003 | 1 | langue | 8C027A38 |
| +0x004 | 30 × 0x1C | inventaire (`InvItem`) | 8C027FF0 |
| +0x34C | 0x24 | `PlayerStats` | ctor, 8C027FF0 |
| +0x370 | 0x50 | apparence (`VisualConfig` : nom +0x370, classe +0x3A1, drapeaux de classe +0x3A4) | ctor, 8C027A38 |
| +0x3C0 | 0x48 | palettes d'actions | ctor, 8C027FF0 |
| +0x408 | 19 | niveaux de techniques | 8C027A38, 8C027FF0 |

## Globales clés

| Adresse | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| 8C42D92C | `player_array` | `TObjPlayer *[12]` | joueurs par identifiant de client | certain |
| 8C428D48 | `local_slot` | u32 | identifiant du client local | certain |
| 8C428D58 | `leader_slot` | u32 | chef de la partie | probable |
| 8C478374 | `num_players` | u32 | nombre de joueurs | probable |
| 8C004000 | `low_ram_guard` | u32[4096] | zone qui doit rester nulle (contrôle d'intégrité) | probable |
| 8C42D6A0 | `pad_system` | PadSystem | manettes ; `pads[port]` de 0x3C octets | probable |
| 8C42D830 | `player_motion_data` | void * | « PlyMotionData » chargé | probable |
| 8C42DA80 | `player_motion_buffers` | u8[12][4096] | matrices de nœuds par joueur | probable |
| 8C42D820 | `battle_mode` | u32 | mode bataille | probable |
| 8C42D82C | `return_city_window` | TWindowReturnCity * | fenêtre « retour à la ville » | probable |
| 8C42D83C | `player_spawn_points` | u32[12][5] | points d'apparition par joueur | probable |
| 8C42D980 | `death_drop_items` | u8[9][28] | objets lâchés à la mort | probable |
| 8C4EC4E0 | `char_file_part1` | void * | données du personnage local | probable |
| 8C480EC0 | `difficulty` | u32 | difficulté (3 = Ultime) | probable |
| 8C45C990 | `tl_03` | TObject * | nœud parent des joueurs | certain |
| 8C45C99C | `tl_06` | TObject * | nœud parent des `TObjPlayerSet` | certain |
| 8C4EA2E0 | `obj_heap` | THeap * | tas des objets | certain |

Pointeurs sans nom dans `symbols/globals.csv`, cités par la preuve (`@sym`) : 8C2EEF50
(`TObjPlayer_class_name`), 8C2F2CD4 (tables de motions par genre de corps, 3 entrées).

Tables de données (`symbols/data-tables.csv`, `docs/21-data-tables.md`) :

| Adresse | Nom | Contenu | Niveau |
|---|---|---|---|
| 8C293650 | `player_base_stats` | stats de base, 9 classes | certain |
| 8C2933C8 | `player_max_stats` | stats maximales, 9 classes | probable |
| 8C29350C | `player_level100_stats` | stats au niveau 100 | probable |
| 8C2933B0 | `player_hp_tp_factors` | facteurs PV/PT par type de classe | probable |
| 8C2937F0 | `player_attack_data` | données d'attaque par classe | probable |
| 8C2936D0 | `player_resist_data` | résistances (nulles) | probable |
| 8C32A148 | `player_level_deltas` | 9 × 200 entrées de 12 octets (gains de stats + expérience cumulée en +8) | certain |
| 8C32F5CC | `player_level_deltas_ptrs` | pointeurs par classe | certain |
| 8C32F5A8 | `player_base_stats_ptrs` | pointeurs par classe | certain |
| 8C2F2D38 | `player_motion_ids_a` | identifiants de motions (s16[7][15]) | probable |
| 8C2F2E30 | `player_motion_ids_b` | identifiants de motions (s16[12][15]) | probable |
| 8C30CA98 | `char_class_names` | noms des 10 classes | certain |

## Structure `TObjPlayer` (0xC7C octets)

Source : la structure déclarée en tête de `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` (offsets
contraints par la correspondance à l'octet), `symbols/field-names.csv`,
`build/src/include/types.h` (`struct TObjPlayer`). Les champs de base (TObject à TObjAction)
servent aussi aux ennemis.

| Offset | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| +0x000 | `name` | char * | nom de classe (« TObjPlayer ») | certain |
| +0x004 | `flags` | u16 | drapeaux de tâche | probable |
| +0x018 | `vtable` | void ** | 8C26C83C | certain |
| +0x01E | `size` | u16 | 0xC7C | certain |
| +0x02C | `room_id` | | salle | probable |
| +0x034 | `entity_flags` | u32 | 0x800 mort, 0x200 touché, 0x400 touché lourd, 0x10000 phase demandée, 0x100000 marche forcée, 0x4000000 invincible, 0x10000000 joueur | probable |
| +0x03C | `pos_x` (y +0x40, z +0x44) | f32 | position | certain |
| +0x064 | `angle_y` | s32 | orientation (65536 = tour) | certain |
| +0x0DC | `collision_spheres` | | sphères de collision | probable |
| +0x0E8 | `motion_ctrl_flags` | u32 | bit 0x10 : motion finie | probable |
| +0x0F0 | `motion_index` | s16 | motion courante | probable |
| +0x0F8 | `motion_frame` | f32 | image de motion | probable |
| +0x108 | `next_motion_speed` | f32 | vitesse de motion | probable |
| +0x110 | `motion_table` | | table de motions | probable |
| +0x118 | `node_matrices` | | tampon de `player_motion_buffers` | probable |
| +0x184 | `stats` | short * | pointe sur +0xC00 | prouvé (8C01FF68) |
| +0x198 | `max_hp` / +0x19A `max_tp` | s16 | PV et PT max | prouvé |
| +0x19C | `bonus_hp_from_materials` / +0x19E PT | s16 | matériaux | prouvé |
| +0x1A2..+0x1B0 | `base_atp`… `cur_dfp` | s16 | stats de base et courantes | probable |
| +0x1B6 | `killer_entity_id` | u16 | dernier attaquant (bits 0xC000 : pas un joueur) | prouvé (8C029528) |
| +0x2C0..+0x2F8 | `permanent_status_type`… `stun_status_frames` | | 5 blocs d'état de 12 octets | probable |
| +0x308 | `player_type` | s16 | 1 local, 2 distant, 3 PNJ, 7 fin | prouvé |
| +0x30A | `phase` | s16 | phase courante | prouvé |
| +0x30C | `phase_step` | s16 | sous-étape | prouvé |
| +0x30E | `last_phase` | s16 | phase précédente | prouvé |
| +0x310 | `phase_mask` | u32 | `1 << phase` | prouvé |
| +0x318 | `velocity_x` (y, z) | f32 | vitesse par image | prouvé |
| +0x330 | `current_hp` | s16 | PV courants | prouvé |
| +0x332 | `current_tp` | s16 | PT courants | prouvé |
| +0x338 | `pad_state` | | manette (local seulement) | prouvé |
| +0x33C / +0x340 | `bp_attack` / `bp_resist` | | pointeurs sur +0xC24 / +0xC54 | prouvé |
| +0x350 | `player_flags` | u32 | 0x10 phase changée, 0x800/0x1000 sol eau/herbe, 0x200000 hors terrain, 0x10000000 pas de lâcher d'arme | prouvé |
| +0x354 | `return_to_hunter_guild` | u32 | après la mort en quête | prouvé |
| +0x35C | `language` | u32 | langue | prouvé |
| +0x36C | `pad_port` | u32 | port de manette | prouvé |
| +0x374 | `class_type` | s32 | 0 hunter, 1 ranger, 2 force | probable |
| +0x378 | `race` | s32 | 0 humain, 1 newman, 2 androïde | probable |
| +0x37C | `floor` | u32 | étage | prouvé |
| +0x380 | `body_kind` | s32 | 0..2 (choisit la table de motions) | prouvé |
| +0x384 | `weapon_motion_type` | s16 | colonne des tables de motions (0..14) | prouvé |
| +0x388 | `player_kind` | s32 | type de création | prouvé |
| +0x398 | `walk_to_position_pos_x` (y, z) | f32 | destination (joueur distant) | prouvé |
| +0x3B0 | `item_spare_flags_a` | u32 | drapeaux cachés dans l'inventaire ; bit 0 = `low_ram_guard` sali | prouvé |
| +0x3B8 | `lock_on` | TLockOnCursor * | curseur | prouvé |
| +0x3BC | `tech_state` | | techniques (voir [34-combat.md](34-combat.md)) | probable |
| +0x418 | palette de photon blast | 0x88 | jauge PB, chaîne (voir [34-combat.md](34-combat.md)) | prouvé (offset) |
| +0x4C0 / +0x4E4 | `action_palette` / `alt_action_palette` | | palettes d'actions | prouvé |
| +0x508 | `death_task` | TObject * | tâche de mort locale | prouvé |
| +0x510..+0x53C | `shrink_*` | | réduction (opcodes de quête F838/F839) | prouvé (offset) |
| +0x570 | `walk_to_position_flags` | u32 | bit 4 : arrivé ; bit 8 : course | prouvé |
| +0x576 | `requested_phase` | s16 | phase demandée | prouvé |
| +0x580..+0x588 | `draw_y_offset`, `death_drop_amplitude`, `death_drop_progress` | f32 | chute à la mort | prouvé |
| +0x5C8 | `invincible_timer` | s32 | images d'invincibilité | prouvé |
| +0x600 | `collision_sphere` | 0x2C | sphère (rayon 5 en +0x60C, masque +0x618) | prouvé |
| +0x6B0..+0x6C0 | `hold_*` | | maintien imposé (6x2C) | prouvé |
| +0x6D8 | `blocked_action_slots` | u32 | boutons bloqués | prouvé |
| +0x6DC..+0x724 | `battle_status`, scores | | mode bataille | prouvé (offset) |
| +0x7B0 | `pk_mode` | u32 | mode PK (6x1B/6x1C) | prouvé |
| +0x7B8 | `telepipe_*` | 0x1C | téléporteur posé | prouvé (offset) |
| +0x7E0 | `death_flags` | u32 | bit 1 : mort (6x4D) ; bit 0 : variante | prouvé |
| +0x7E4 | `char_name` | char[16] | début de l'apparence (0x50 octets) | prouvé (offset) |
| +0x815 | `char_class` | u8 | classe (0..8) | probable |
| +0x818 | `class_flags` | u32 | 0x20 hunter, 0x40 ranger, 0x10 androïde, 8 newman, 2 féminin | prouvé (8C0265B4, 8C0265F4) |
| +0xBC8 | `ply_item` | TPlyItem * | inventaire | prouvé |
| +0xBCC | `equipped_items[13]` | | objets équipés (6 = arme, 1 mag, 2 armure, 3 bouclier) | prouvé (offset) |
| +0xC00 | `atp`… `meseta` | PlayerStats 0x24 | voir ci-dessous | prouvé |
| +0xC24 | `attack_data` | 0x30 | copie de `player_attack_data` | prouvé |
| +0xC54 | `resist_data` | 0x20 | copie de `player_resist_data` | prouvé |
| +0xC74 | `player_tag` / +0xC78 `guild_card_number` | | identité réseau | prouvé (offset) |

`PlayerStats` (+0xC00, 0x24 octets ; disposition prouvée par 8C02525C et 8C024C88) :

| Offset | Champ | Type |
|---|---|---|
| +0x00 | atp | s16 |
| +0x02 | mst | s16 |
| +0x04 | evp | s16 |
| +0x06 | hp | s16 |
| +0x08 | dfp | s16 |
| +0x0A | ata | s16 |
| +0x0C | lck | s16 |
| +0x0E | esp | s16 |
| +0x10 | attack_range | f32 |
| +0x14 | knockback_range | f32 |
| +0x18 | level | s32 (0..199) |
| +0x1C | exp | s32 |
| +0x20 | meseta | s32 |

Entrée de `player_level_deltas` (12 octets, `struct LevelDelta` de la preuve) : octets atp, mst,
evp, hp, dfp, ata, lck, tp, puis `exp` cumulée en s32 à +8.

## Vtable 8C26C83C (slots surchargés)

Un slot `n` est le mot `vtable + 8 + 4·n` (deux mots nuls en tête). Lu dans `build/baserom.bin`
(décalage = adresse − 0x8C000000) : slot 0 = 8C01FA18, slot 1 = 8C0216F4, slot 24 = 8C02C368,
slot 72 = 8C02C984. Noms : `symbols/method-names.csv`, rôles : `symbols/slot-names.csv`.

| Slot | Adresse | Nom | Rôle |
|---|---|---|---|
| 0 | 8C01FA18 | `TObjPlayer_dtor` | destructeur |
| 1 | 8C0216F4 | `TObjPlayer_update` | `run_task` |
| 2 | 8C021840 | `TObjPlayer_render` | rendu |
| 3 | 8C02CC08 | `TObjPlayer_render_shadows` | ombres (vide) |
| 7 | 8C021164 | `TObjPlayer_reset` | `reset` |
| 13 | 8C019B08 | `TObjPlayer_get_name` | nom du personnage |
| 15 | 8C02B258 | `TObjPlayer_add_exp` | expérience |
| 18 / 19 | 8C0245A4 / 8C0245B4 | `TObjPlayer_snap_to_floor` / `TObjPlayer_snap_point_to_floor` | sol |
| 20 | 8C02AFC0 | `TObjPlayer_is_my_update_frame` | image à moi |
| 24 | 8C02C368 | `TObjPlayer_take_physical_damage` | dégâts (0 si distant) |
| 44..51 | 8C029FEC..8C02A168 | `TObjPlayer_update_poison`… `TObjPlayer_update_defense_status` | états |
| 72 | 8C02C984 | `TObjPlayer_revive` | réanimation |
| 73 | 8C02CC0C | `TObjPlayer_set_technique_level` | techniques |
| 74 | 8C0230E4 | `TObjPlayer_pick_up_item` | ramassage ([33-objets.md](33-objets.md)) |
| 76 | 8C022D20 | `TObjPlayer_get_node_point` | point d'un nœud |
| 78 | 8C1EB5B0 | `TObjPlayer_process_attack_hits` | coups portés ([34-combat.md](34-combat.md)) |
| 80 | 8C025570 | `TObjPlayer_recalc_stats` | stats |
| 82..84 | 8C0277BC, 8C02CC30, 8C02CC44 | `TObjPlayer_charge_photon_blast`, `TObjPlayer_drain_photon_blast`, `TObjPlayer_add_photon_chain` | PB |
| 85 | 8C029BC0 | `TObjPlayer_send_status_change` | envoi d'état |

Les autres slots (5, 6, 9, 12, 16, 17, 22, 23, 25..43, 52..71) restent ceux de TObjAction
8C26D23C ou de ses parents ; leurs rôles sont dans `symbols/slot-names.csv`.

## Phases du joueur

Répartiteur 8C1E92F4 `player_phase_dispatch(p, phase, événement)` (prouvé). Chaque gestionnaire
(par exemple 8C1E94AC `player_phase_stand_handler`) est un `switch` sur l'événement :

| Événement | Rôle | Qui l'envoie |
|---|---|---|
| 0 | entrée (`_enter` : sortie de l'ancienne phase par l'événement 6, puis `player_set_phase`) | réception 6x, `Player_state_enter_dead_A`, interruptions |
| 1 | mise à jour par image (`_update`) | 8C0216F4 `TObjPlayer_update` |
| 2 | entrée manette (`_handle_input`) | 8C0221AC, joueur local |
| 3 | mise à jour locale (`_local_update`) | 8C0221AC, local et PNJ |
| 5 | « envoi » : passage décidé localement, envoie la sous-commande puis entre | `handle_input`, `check_interrupts` |
| 6 | sortie (`_leave`) | `_enter` de la phase suivante |
| 7 | interruptions (`_check_interrupts`, souvent `player_check_interrupt_phases`) | 8C0221AC |
| 8 | mise à jour distante (`_remote_update`) | 8C0221AC, joueur distant |

| Phase | Gestionnaire | Sous-commande d'envoi | Niveau du nom |
|---|---|---|---|
| 1 | 8C1E94AC `player_phase_stand_handler` | 6x3E (arrêt) | probable |
| 2 | 8C1E9ADC `player_phase_walk_handler` | 6x40 | probable |
| 3 | 8C1EA29C `player_phase_03_handler` | — (corps vides sauf les interruptions) | inconnu |
| 4 | 8C1EA378 `player_phase_run_handler` | 6x42 | probable |
| 5 / 6 / 7 | 8C1EA9EC `player_phase_attack1_handler`, 8C1EBC10 `player_phase_attack2_handler`, 8C1EC1A8 `player_phase_attack3_handler` | 6x43 / 6x44 / 6x45 | probable |
| 8 | 8C1EC634 `player_phase_technique_handler` | 6x47 | probable |
| 9 | 8C1ED594 `player_phase_photon_blast_handler` | PB | probable |
| 10 | 8C1EE0EC `player_phase_shield_hit_handler` | 6x4A | probable |
| 11 | 8C1EE5F8 `player_phase_set_angle_handler` | 6x51 | probable |
| 12 | 8C1EE3E8 `player_phase_switch_handler` | 6x50 | probable |
| 13 | 8C1EE7A8 `player_phase_minor_hit_handler` | 6x4B | probable |
| 14 | 8C1EEBB8 `player_phase_major_hit_handler` | 6x4C | probable |
| 15 | 8C1EF0F4 `player_phase_death_handler` | 6x89 + 6x4D | probable |
| 16 | 8C1F00C0 `player_phase_animation_state_handler` | 6x52 | probable |
| 17 | — (absente du `switch`) | — | analyse certaine |
| 18 | 8C1EFC4C `player_phase_revive_handler` | 6x4F | probable |
| 19 | 8C1F0460 `player_phase_19_handler` (gel ; lutte au stick) | 6x53 + 6x2F | probable |
| 20 | 8C1F08E4 `player_phase_warp_handler` | 6x55 | probable |
| 21 | 8C1F0E94 `player_phase_set_position_handler` | 6x56 | probable |
| 22 | 8C1F1198 `player_phase_out_of_area_handler` | 6x57 | probable |
| 23 | 8C1F15A8 `player_phase_lobby_animation_handler` | 6x58 | probable |

Les numéros de phase et l'aiguillage sont prouvés ; les noms des phases viennent des
sous-commandes newserv et de la lecture des corps. `phase_mask & 0x1E000` (phases 13 à 16)
bloque `player_request_phase` : on ne peut pas demander une phase pendant un coup reçu.

## Autres sous-systèmes du joueur (renvois)

| Sujet | Fonctions (exemples) | Où lire |
|---|---|---|
| Équipement | 8C02231C `player_send_equip_item`, 8C022388 `sub6x25_handler`, 8C0226C4 `TObjPlayer_unequip_units` | [33-objets.md](33-objets.md) |
| Ramassage, lâcher, achat | 8C0230E4 `TObjPlayer_pick_up_item`, 8C02349C `player_drop_inventory_item`, 8C023A44 `player_buy_item` | [33-objets.md](33-objets.md) |
| Palette d'actions | 8C028860 `player_execute_palette_slot`, 8C028B3C `player_handle_palette_buttons` | [37-menus.md](37-menus.md) (HUD), [34-combat.md](34-combat.md) |
| Photon blast | 8C02738C `player_update_photon_blast_trigger`, 8C0277BC `TObjPlayer_charge_photon_blast` | [34-combat.md](34-combat.md) |
| Coups | 8C1EAE74 `player_phase_attack_update`, 8C1AAF70 `player_attack_chain_combo` | [34-combat.md](34-combat.md) |
| Mode PK | 8C02AB64 `player_is_pk_mode`, 8C02AC18 `player_enable_pk_mode` | ici (prouvés, `tests/mwshc/player_o2.cpp`) |
| Furtivité | 8C02B0C8 `player_enable_stealth`, 8C02B1A0 `player_disable_stealth` (6x7A/6x7B) | idem |
| Mode bataille | 8C02B2D8 `battle_rules_apply_to_players`, 8C02BC00 `battle_score_add_kill` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` |
| Téléporteurs | 8C0B4DC4 `player_take_telepipe_spawn_point`, 8C02A438 `player_send_teleport` | [35-cartes.md](35-cartes.md) |
| Opcodes de quête | 8C02C6C0 `qop_kill_player_schedule`, 8C02C714 `qop_F87D_kill_player_apply` | [36-quetes.md](36-quetes.md) |
| Sous-commandes | 8C021DCC `sub6x1F_handler`, 8C029C14 `sub6x0C_handler`… | [20-reseau.md](20-reseau.md) |

## Points d'accroche

1. **Remplacer une méthode de TObjPlayer** : écrire une nouvelle adresse dans le mot
   `8C26C83C + 8 + 4·slot` de la vtable (`.data`, une seule copie). Exemple : slot 24
   (8C02C368 `TObjPlayer_take_physical_damage`) pour modifier les dégâts reçus ; slot 15
   (8C02B258 `TObjPlayer_add_exp`) pour l'expérience. Tous les joueurs (locaux, distants, PNJ,
   fin) partagent la vtable : tester `player_type` (+0x308) dans le crochet.
   `TObjPlayerEnding` a sa propre vtable 8C283BE0 (non touchée).
2. **Changer une phase** : 8C1E92F4 `player_phase_dispatch` est un `switch` compilé en table de
   sauts (saut en 8C1E9310, table de 24 mots en 8C1E9314 ; `symbols/jump-tables.csv`) ; remplacer l'appel d'un gestionnaire, ou le premier
   mot d'un gestionnaire (`bra` vers le code ajouté). Un gestionnaire est appelé pour tous ses
   événements : filtrer `r5` (l'événement).
3. **Changer la courbe d'expérience ou les gains de stats** : table 8C32A148
   `player_level_deltas` (9 classes × 200 entrées de 12 octets, `exp` cumulée en +8). Lue par
   8C1A7764 `player_get_level_delta` et 8C1A77C8 `class_get_exp_for_level`. Stats de départ et
   plafonds : 8C293650 `player_base_stats`, 8C2933C8 `player_max_stats`.
4. **Agir à chaque image sur le joueur local** : 8C0248BC `TObjPlayer_update_subsystems` est
   appelé une fois par joueur et par image par 8C0216F4 ; tester `p == player_array[local_slot]`.
5. **Mort** : 8C029528 `LocalPlayer_death_update` est un rappel passé à `TScreenFadeHalf`
   (pointeur de fonction chargé du pool de 8C1EF724) : remplacer ce littéral change la suite
   de la mort locale sans toucher au reste.
6. **PV de réanimation** : 8C02C998 `player_revive_restore_hp` est le seul point commun de
   8C027910, 8C02C984, 8C02AD64 et 8C027998.
7. **Vitesse de déplacement** : 8C03B7F8 `player_scale_motion_speed` (appelé par
   8C03B888 `player_get_run_motion_speed` avec 1,5 pour la course et par la marche).

## Pièges

- **`low_ram_guard`** 8C004000..8C007FFF : 8C01E790, 8C01E814, le ctor, 8C01FEEC, 8C01FF68,
  8C01FBE8 et 8C01E648 bouclent **à l'infini** si un seul mot de cette zone n'est pas nul.
  8C024C88 et 8C027FF0 posent seulement le bit 0 de `item_spare_flags_a` (+0x3B0), qui est
  sauvegardé dans l'inventaire. Ne jamais loger de code ni de données de patch dans cette zone.
- **Bits de triche** : 8C02C390 `player_clamp_stats_to_class_max` pose 0x20 dans +0x3B0 si une
  stat dépasse le max de classe. Un patch qui augmente les stats doit aussi relever
  `player_max_stats`, sinon le personnage est marqué à la sauvegarde.
- **Dumps patchés** : les valeurs des champs +0x7E4..+0xC20 dans `symbols/field-names.csv` sont
  confirmées par des dumps newserv patchés (docs/84). Seules les dispositions reprises ici le
  sont aussi par le code prouvé.
- **Le type 2 ne calcule rien** : un patch de dégâts ou d'expérience sur un joueur distant ne
  sert à rien ; il faut le faire chez le client qui le pilote (ou changer les sous-commandes).
- **Événement 5** : passer à une phase par l'événement 0 ne prévient pas les autres clients ;
  l'événement 5 envoie la sous-commande. Un patch local qui force une phase doit utiliser 5.
- **Aides en ligne** : `get_player_by_id` (8C021EF8) est souvent recopié en ligne (`local_player()`,
  `player_by_id`) ; patcher la fonction ne change pas les copies.
- **Nom de vtable résiduel** (corrigé en phase 139) : `symbols/classes.csv` associe encore
  « THunterGuildSeqOnlineTask » à 8C26D6EC, le parent TObjColli de TObjPlayer ; `symbols/vtables.csv`
  donne `TObjColli`. La preuve `tests/mwshc/units/THunterGuildSeqOnlineTask_8C052214.cpp` garde l'ancien nom de fichier.
- **Constructeurs non prouvés** : 8C01E920, 8C01EF50, 8C01F4F0 diffèrent de 28 octets de la
  source (`near`) ; l'ordre des appels est sûr, pas l'ordre des écritures de champs.
- **Noms d'unité trompeurs** : les phases du joueur sont dans l'unité `TObjWarpBoss_8C1E7C88`.
- **Flottants** : les vitesses et angles utilisent `njSin`/`njCos` et `atan2f` ; pas de souci de
  FPSCR propre au joueur repéré ici (voir le lot 4).

## Zones inconnues

- Phase 3 (8C1EA29C `player_phase_03_handler`) : seul l'événement 7 agit (saut vers
  `player_check_interrupt_phases`, 6 octets) ; les autres font 4 octets (`rts`) ; rôle inconnu.
- Type de création 6 (`player_type` 6) : aucun appelant trouvé.
- Champs +0x38C, +0x394, +0x5C4 : rôles inconnus.
- Rôle exact des bits de `item_spare_flags_b` (+0x3B4).
- `TObjEvtPlayer` : rôle précis à lire dans `build/src/game/units/TObjEvtPlayer.c`.

## Auto-contrôle

20 paires « adresse `nom` » tirées au hasard (graine 2026) parmi les 99 du document, relues contre
la preuve ou le pseudo-C :

| Élément | Vérifié contre | Résultat |
|---|---|---|
| 8C022388 `sub6x25_handler` (équipement reçu) | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` (G_EquipItem_6x25) | juste |
| 8C02B258 `TObjPlayer_add_exp` (terrain seulement, plafond) | idem | juste |
| 8C1A7764 `player_get_level_delta` | `tests/mwshc/units/unit_8C1A7764.cpp` | juste |
| 8C1A77C8 `class_get_exp_for_level` (mot +8 de l'entrée, niveau borné 0..199) | idem | juste |
| 8C1EE7A8 `player_phase_minor_hit_handler` = phase 13 | aiguillage de 8C1E92F4 | juste |
| 8C0221AC `TObjPlayer_dispatch_phase_events` | preuve | juste |
| 8C028B3C `player_handle_palette_buttons` (appelé par les `handle_input`) | preuve des phases | juste |
| 8C1EC1A8 `player_phase_attack3_handler` = phase 7 | 8C1E92F4 | juste |
| 8C1EE0EC `player_phase_shield_hit_handler` = phase 10 | 8C1E92F4 | juste |
| 8C1EA29C `player_phase_03_handler` | tailles dans `symbols/functions.csv` | **corrigé** (« tous vides » → l'événement 7 agit) |
| 8C08A784 `TObjPlayerSet_create` | `tests/mwshc/units/TObjPlayerSet.cpp` | juste |
| 8C1EA9EC `player_phase_attack1_handler` = phase 5 | 8C1E92F4 | juste |
| 8C1E9ADC `player_phase_walk_handler` = phase 2 | 8C1E92F4 | juste |
| 8C24D96C `TPlayerBattleCtrl_ctor` | `tests/mwshc/units/TPlayerBattleCtrl.cpp` | juste |
| 8C42D92C `player_array` (12 cases, écrit par 8C021F20) | preuve | juste |
| 8C110BA8 `TNpcPlayerCtrl_ctor` | `symbols/class-hierarchy.csv` | juste |
| 8C293650 `player_base_stats` | `docs/21-data-tables.md` | juste |
| 8C1EBC10 `player_phase_attack2_handler` = phase 6 | 8C1E92F4 | juste |
| 8C0A5E34 `TCameraModePlayer_ctor` | `symbols/class-hierarchy.csv` | juste |
| 8C0293A8 `local_player_disable_warp` (bit 0x8000 de +0x350) | preuve | juste |

Résultat : 19 justes, 1 corrigé. Avant le tirage, 12 niveaux sous-estimés (« probable » pour des
fonctions prouvées) ont été relevés après contrôle de `symbols/proofs.csv`.
