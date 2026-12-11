# 30 — Jeu : vue d'ensemble (lot 3, phase 138)

_Rédigé le 2026-12-11. Lot 3 de `specs/137-arch-1/`. Docs voisins : `docs/arch/31-joueurs.md` à
`docs/arch/37-menus.md` (un par sujet). Moteur (tâches, tas, rendu) : [10-moteur.md](10-moteur.md) (lot 1).
Réseau (commandes, sous-commandes 6x) : [20-reseau.md](20-reseau.md) (lot 2). ABI et méthode de patch :
[40-patch-sh4.md](40-patch-sh4.md) (lot 4)._

## 0. Lire ce document

- Ce document donne le **cadre commun** à tout le jeu : modes de partie, tables d'initialisation,
  entités (identifiants, liste, accès), chaîne de classes commune aux joueurs et aux ennemis, vtable
  de `TObjAction`, drapeaux d'entité, fonctions communes de déplacement.
- Les détails par sujet sont dans les sous-documents (§9).
- Niveaux : **prouvé** = fonction recompilée à l'octet (fichier `tests/mwshc/...` cité) ; **analyse
  certaine** = lu dans le code ou une table sans doute ; **probable** ; **hypothèse**. Les noms de
  `symbols/` gardent leur colonne `confidence` (souvent `probable` même quand le corps est prouvé :
  la preuve porte sur le code, pas sur le nom).
- Domaines patchés dans 22 dumps sur 23 (objets, expérience, PNJ, mort/réanimation, quêtes, fichier de
  personnage, `docs/84-newserv-patched-dumps.md`) : rien ici ne tient par les seuls dumps.

## 1. Rôle et schéma d'appel

Le jeu tourne dans deux modes de la boucle principale : le mode 15 (hors ligne) et le mode 16 (en
ligne). La table des modes est 8C2EECB0 `game_mode_table` (29 entrées {init ; boucle ; fin} de 0xC
octets ; analyse certaine, lue dans l'image). Le moteur appelle l'entrée du mode courant
8C42D600 `game_mode` (voir docs/arch/10-moteur.md).

```
boucle principale (lot 1)
└─ game_mode_table[16] (en ligne)                         [prouvé : tests/mwshc/units/game_mode_online.cpp]
   ├─ 8C114FA4 game_mode_online_init
   │   ├─ call_init_table(table 8C31BC48, 0x108)           33 paires {init ; fin} (§4)
   │   ├─ map_sets_load_single_area(15, "map_visuallobby")
   │   ├─ new TLobby(tl_su) ; new TGameProtocol(tl_su)      (lot 2)
   │   ├─ area_dispatch = étage 15 (lobby) ; area_dispatch_init(&area_dispatch)   (35-cartes)
   │   └─ lobby_spawn_players_on_join()                     (31-joueurs)
   ├─ 8C115210 game_mode_online_run
   │   ├─ hors quête : 8C11523C game_mode_online_frame
   │   │   ├─ pad_update_states ; TMainTask_run_task(main_task) ; render ; render_shadows
   │   │   ├─ quest_start_requested()  → game_mode_online_start_quest()
   │   │   ├─ floor_change_requested() → game_mode_online_change_floor()
   │   │   └─ should_leave_game == 1   → lobby_enter_from_game()
   │   └─ en quête : 8C1153E0 game_mode_online_quest_frame (même schéma)
   └─ 8C115588 game_mode_online_release : call_release_table(table 8C31BC48, 0x108)
```

Le mode 15 (8C0E7AB4 `game_mode_offline_init`, prouvé dans `tests/mwshc/units/game_mode_offline_init.cpp`)
suit le même plan : table 8C313BE8 (35 paires), `TObjPlayer_create` du joueur local, `local_slot = 0`,
puis `area_dispatch_init`. Sa boucle est 8C0E7C9C `game_mode_offline_frame` (prouvé,
`tests/mwshc/units/str_TFileLoading.cpp`).

À chaque image, tout le jeu passe par l'arbre de tâches : `TMainTask_run_task` appelle `run_task`
(slot 1) de chaque objet, liste par liste (`tl_00` … `tl_07`, `tl_particle` ; lot 1). Les joueurs
sont enfants de 8C45C990 `tl_03` (prouvé : `game_mode_online_change_floor` les y rattache,
`tests/mwshc/units/game_mode_online.cpp`). Les ennemis, objets de carte, effets et fenêtres sont
dans les autres listes (répartition exacte : hypothèse, voir les sous-documents).

### 1.1 Changement d'étage et début de quête

8C115660 `game_mode_online_change_floor` (prouvé) fait, dans l'ordre :

1. `root_protocol_set_pings_only` ; `local_player_send_set_invisible` ; arrêt de la musique.
2. `capture_leader_stats_and_section_id(leader_stats, leader_slot)`.
3. Chaque joueur 0..11 (`get_player_by_id`) est **détaché** vers un `TObject` temporaire sur la pile.
4. `TMainTask_tl_delete_children(main_task)` : toutes les autres tâches meurent (ennemis, objets,
   fenêtres de l'étage).
5. `area_dispatch_release` ; si `area_transition_get_kind(&area_dispatch) == 2` : remise des
   compteurs d'identifiants (0x1000 et 0x4000), `call_init_table(table 8C31BD50, 64)`, remise des
   objets au sol.
6. `area_dispatch_init(&area_dispatch)` : chargement du nouvel étage (35-cartes).
7. Chaque joueur est rattaché à `tl_03` et reçoit `on_floor_loaded` (méthode virtuelle, 31-joueurs).
8. `lobby_spawn_players_on_join` ; `TQuestThread_create_floor_handler` (36-quetes) ;
   `char_file_save_to_vmu(0)`.

8C11585C `game_mode_online_start_quest` (prouvé) suit le même plan, mais vide aussi les sets et les
traitants d'étage de quête, crée le script (`quest_script_create`, `new TQuestThread`), charge le .dat
(`quest_dat_load`) et met 8C4ED300 `is_in_quest` à 1. Hors ligne : 8C0E7FE4
`game_mode_offline_change_floor` et 8C0E8134 `game_mode_offline_start_quest` (prouvés,
`tests/mwshc/units/str_TFileLoading.cpp`).

## 2. Chaîne de classes commune

Tout ce qui vit dans un étage (joueur, ennemi, objet de carte, objet au sol) descend de `TObject`.
La chaîne des personnages est (source : `symbols/class-hierarchy.csv`, colonnes ctor et dtor) :

| Classe | Vtable | Slots | Taille | Ctor | Dtor | Descendants | Niveau |
|---|---|---:|---|---|---|---:|---|
| `TObject` | 8C26CAA4 (`TObject`) | 5 | 0x20 | 8C0330E4 `TObject_ctor` | 8C03311C `TObject_dtor` | 1 114 | prouvé (`tests/mwshc/tobject.cpp`) |
| `TObjBase` | 8C26C7FC (`TObjBase`) | 14 | ≥ 0x88 | 8C01D1EC `TObjBase_ctor` | 8C01D2B0 | 572 | prouvé (`tests/mwshc/units/TObjMotion.cpp`) |
| `TObjColli` | 8C26D6EC (`TObjColli`) | 15 | 0xE4 | 8C052214 | 8C052284 | 511 | analyse |
| `TObjMotion` | 8C26C7B8 (`TObjMotion`) | 15 | 0x134 | 8C01C488 | 8C01C500 | 156 | analyse |
| `TObjAction` | 8C26D23C (`TObjAction`) | 86 | ≤ 0x350 | 8C043774 `TObjAction_ctor` | 8C043A3C `TObjAction_dtor` | 144 | dtor prouvé (`tests/mwshc/dtors.cpp`) ; ctor non prouvé |
| `TObjEnemy` | 8C26C4FC (`TObjEnemy`) | 89 | 0x390 | 8C012008 `TObjEnemy_ctor` | 8C0120F4 | 105 | prouvé (`tests/mwshc/units/TObjAction_8C012008.cpp`) |
| `TObjPlayer` | 8C26C83C (`TObjPlayer`) | 87 | 0xC7C | 8C01E920 `TObjPlayer_ctor` (et 8C01EF50, 8C01F4F0) | 8C01FA18 | 1 | analyse certaine (nom confirmé par le code, `docs/05-class-hierarchy.md`) |

Tailles : `build/src/include/types.h` (commentaires `size`). Les familles par sous-document :

- `TObjAction` → `TObjPlayer` (31), `TObjEnemy` (32 ; ses filles : `TObjEne*`, `TBoss4*`,
  `TObjGrass`, mais aussi `TObjNpcBase` et `TObjNpcTown` : les PNJ sont des « ennemis »),
  `TOTrap`, `TOMine`, `TObjContainerBase`, `TOAttackableCol` (objets de carte frappables, 35),
  `TPhotonLaser`, `TPhotonLine` (34).
- `TObjColli` → `TItem` (objets au sol, 33), `TObjDoor`, `TODecorBase`, `TObjWarpBase`,
  `TObjCollision`, `TObjQuestColBase`… (35).
- `TObject` direct → fenêtres (`TWindowBase`, 37), écrans `TAd*` (37), effets, `TQuestThread` (36).
- `TItemWeapon` (8C26E5CC, 126 filles) : comportement des armes en main (33 et 34).

Une vtable DC commence par **deux mots nuls** ; le slot n est à `vtable + 8 + 4n`. L'objet porte sa
vtable en +0x18 (`docs/03-classes-rtti.md`, prouvé par `TObject`).

## 3. Entités : identifiants, liste, accès

### 3.1 Identifiants

L'identifiant d'entité est le `u16` en +0x20 (`TObjBase`, juste après l'en-tête `TObject`). Il sert
à tout le réseau (sous-commandes 6x) et à la liste triée.

| Plage | Catégorie | Bit de `entity_flags` (+0x34) | Compteur | Source |
|---|---|---|---|---|
| 0x0000–0x000B | joueurs (12 emplacements) | 0x10000000 | 8C42D680 `entity_id_next` | prouvé : 8C01D610 `entity_assign_id` (`tests/mwshc/units/TObjMotion.cpp`) |
| 0x1000–0x3FFF | ennemis (et PNJ) | 0x20000000 (posé par `TObjEnemy_ctor`) | 8C42D682 `next_enemy_entity_id` | prouvé (même fichier ; `tests/mwshc/units/TObjAction_8C012008.cpp`) |
| 0x4000–0xFFFE | objets de carte et autres | 0x40000000 ou aucun | 8C42D684 `next_object_entity_id` | prouvé |
| 0xFFFF | aucun / pas encore attribué | — | — | prouvé (`entity_assign_id` n'agit que si id == 0xFFFF) |

- 8C01D610 `entity_assign_id` (prouvé) prend le compteur de la catégorie et l'avance de `n + 1`.
- 8C01D5E8 `entity_reserve_enemy_ids` et 8C01D5FC `entity_reserve_object_ids` (prouvés) réservent un
  bloc (ennemis en groupe, boss).
- 8C01D384 `entity_ids_reset` (prouvé) remet les compteurs à 0 / 0x1000 / 0x4000 ; il est dans les
  tables d'init de mode (§4). `game_mode_online_change_floor` remet aussi les deux compteurs en ligne.
- Les identifiants des ennemis sont **attribués dans l'ordre des fichiers de set**. Ils doivent
  être les mêmes sur toutes les consoles : c'est ainsi que les sous-commandes 6x désignent un ennemi.
  Un patch qui crée un ennemi de plus décale tous les suivants (piège §8).

### 3.2 Liste des entités

| Adresse | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| 8C477D40 | `entity_list` | `TObject *[396]` | entités triées par id croissant | analyse (code prouvé : `tests/mwshc/units/entity.cpp`) |
| 8C478370 | `entity_count` | u32 | entrées occupées | idem |
| 8C478374 | `num_players` | u32 | id < 0x1000 dans la liste | idem |
| 8C478378 | `num_enemies` | u32 | id 0x1000..0x3FFF | idem |
| 8C47837C | `entity_list_count` | s32 | id ≥ 0x4000 (nom trompeur : c'est le nombre d'objets) | idem |
| 8C42D92C | `player_array` | `TObjPlayer *[12]` | joueurs par emplacement | analyse certaine |
| 8C428D48 | `local_slot` | u32 | emplacement du joueur local | analyse certaine |
| 8C428D58 | `leader_slot` | u32 | chef de partie | probable |
| 8C478380 | `collision_hit_list` | `void *[16]` | entités touchées dans l'image | probable |

Fonctions (toutes prouvées dans `tests/mwshc/units/entity.cpp` sauf mention) :

| Adresse | Nom | Rôle |
|---|---|---|
| 8C0540E0 | `get_entity_by_id` | 0xFFFF → NULL ; id < 12 → `get_player_by_id` ; sinon dichotomie dans `entity_list` ; 199 appelants |
| 8C021EF8 | `get_player_by_id` | `player_array[id]` si id < 12 (prouvé, `tests/mwshc/player_handlers.cpp`) |
| 8C012A14 | `get_enemy_by_id` | dichotomie dans la tranche des ennemis (prouvé, `tests/mwshc/units/TObjAction_8C012008.cpp`) |
| 8C054178 | `entity_list_insert` | insertion triée ; refuse un id déjà présent ; met à jour les trois compteurs |
| 8C054290 | `entity_register` | `entity_assign_id(e, 0)` puis `entity_list_insert(e)` ; appelé en fin de ~145 constructeurs |
| 8C0542B0 | `entity_list_remove` | retrait par dichotomie ; appelé par ~139 destructeurs (dont `TObjEnemy`) |
| 8C05439C | `entity_list_clear` | 0x18C entrées à NULL |
| 8C0522D8 | `entity_system_reset` | compteurs à 0, listes vidées (prouvé, `tests/mwshc/units/THunterGuildSeqOnlineTask_8C052214.cpp`) |
| 8C021F20 | `TObjPlayer_register` | `player_array[id] = this` (détruit l'occupant précédent) puis `entity_list_insert` (prouvé, `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`) |
| 8C0216C0 | `TObjPlayer_unregister` | inverse (prouvé, même fichier) |
| 8C02A94C | `player_array_for_each` | rappel sur chaque joueur non nul (prouvé, même fichier) |
| 8C02A70C | `entity_is_player_object` | vrai si le parent de tâche est `tl_03` (prouvé, même fichier) |

## 4. Tables d'initialisation de mode

Chaque mode de jeu appelle 8C013620 `call_init_table` sur une table de paires {init ; fin}, puis
8C01364C `call_release_table` à la sortie (fins appelées de la dernière à la première). Les deux sont
prouvées (`tests/mwshc/units/gap_8C013620.cpp`). Les tables n'ont pas de nom dans `symbols/` ; leurs
adresses sont citées par les preuves (`@sym`).

Table 8C31BC48 (mode en ligne, 0x108 octets = 33 paires ; lue dans l'image, analyse certaine) :

| # | Init | Fin | Sous-document |
|---:|---|---|---|
| 0 | 8C04C5CC `text_system_init` | 8C04C630 `language_resources_release` | 37 |
| 1 | 8C087468 `small_font_init` | 8C087478 `small_font_release_stub` | 37 |
| 3 | 8C1BF100 `window_roots_init_default` | 8C1BF188 `window_roots_release` | 37 |
| 4 | 8C0DCCB4 `window_ctrl_system_init` | 8C0DCCDC `window_ctrl_system_release` | 37 |
| 6 | 8C179728 `battle_param_init` | 8C1797BC `battle_params_release` | 32, 34 |
| 7 | 8C01D384 `entity_ids_reset` | 8C01D3AC `entity_ids_release_stub` | 30 |
| 8 | 8C0522D8 `entity_system_reset` | 8C052314 `entity_system_clear_lists` | 30 |
| 11 | 8C13F784 `pl_model_pool_init` | 8C13F7B0 `pl_model_pool_release` | 31 |
| 12 | 8C01E648 `load_player_motion_data` | 8C01E734 `player_release_motion_data` | 31 |
| 13 | 8C073550 `item_scene_init` | 8C07359C `item_scene_release` | 33 |
| 14 | 8C09F2B8 `set_data_table_load` | 8C09F388 `set_data_table_free` | 35 |
| 15 | 8C09D460 `map_sets_alloc` | 8C09D5B4 `map_sets_free` | 35 |
| 16 | 8C186FF8 `set_event_heap_create` | 8C18702C `set_event_heap_destroy` | 35, 36 |
| 19 | 8C03D22C `floor_set_flags_clear` | 8C03D244 `quest_set_flags_clear` | 35, 36 |
| 21 | 8C1A09E8 `shop_params_init` | 8C1A0A54 `shop_params_release` | 33 |
| 22 | 8C159578 `quest_failure_registers_reset` | 8C159598 `quest_failure_registers_release` | 36 |
| 23 | 8C1738E4 `quest_floor_handlers_reset` | 8C173904 `quest_floor_handlers_release` | 36 |
| 24 | 8C1BE34C `main_warp_state_init` | 8C1BE368 `main_warp_state_release_stub` | 35 |
| 28 | 8C21F6A8 `symbol_chat_state_init` | 8C21F6C4 `symbol_chat_state_release_stub` | 37 |
| 30 | 8C20AD64 `word_select_data_load` | 8C20B230 `word_select_data_release` | 37 |
| 31 | 8C207F98 `quest_download_state_reset` | (aucune) | 36 |
| 32 | 8C24EE24 `player_battle_system_init` | 8C24EF34 `player_battle_system_release` | 31, 34 |

Lignes omises : 2 (clavier), 5 (horloge), 9 (brouillard), 10 (lumières), 17 (radar), 18 (démo),
20 (gel), 25 à 27, 29 (courrier, fenêtres, chronomètre). La table hors ligne 8C313BE8 (0x118 octets,
35 paires) a les mêmes lignes, plus 8C242D34 `challenge_mode_area_init` en tête et 8C1864D0
`map_sets_load_all_areas`, 8C18704C `set_events_init`, sans `quest_download_state_reset`. La petite
table 8C31BD50 (8 paires) sert au changement d'étage « type 2 » : 8C09F3C4 `set_data_table_reload`,
8C09D620 `map_sets_clear`, 8C179A10 `battle_param_load`…

## 5. Champs communs (TObjBase → TObjAction)

Source : `symbols/class-fields.csv` et `symbols/field-names.csv` (colonnes provenance et confidence).
Les noms marqués « certain » sont confirmés par une sous-commande réseau ou une preuve.

| Off. | Classe | Champ | Type | Notes | Niveau |
|---|---|---|---|---|---|
| +0x00 | `TObject` | `name` | `const char *` | nom de classe | prouvé |
| +0x04 | `TObject` | `flags`, +0x06 `id` | u16, u16 | drapeaux de tâche (lot 1) | prouvé |
| +0x08..+0x14 | `TObject` | `prev`, `next`, `up`, `down` | `TObject *` | arbre de tâches | prouvé |
| +0x18 | `TObject` | `vtable` | `void **` | | prouvé |
| +0x20 | `TObjBase` | id d'entité | u16 | §3.1 | prouvé |
| +0x28 | `TObjBase` | `texlist` | ptr | | probable |
| +0x2C | `TObjBase` | `room_id` | | salle de l'étage | probable |
| +0x34 | `TObjBase` | `entity_flags` | u32 | §6 ; appelé `game_flags` par newserv | probable (bits prouvés) |
| +0x38 | `TObjBase` | `model` | ptr | modèle Ninja | probable |
| +0x3C/+0x40/+0x44 | `TObjBase` | `pos_x`, `pos_y`, `pos_z` | f32 | position | certain |
| +0x48..+0x50 | `TObjBase` | `prev_pos_*` | f32 | position de l'image précédente | probable |
| +0x54..+0x5C | `TObjBase` | `spawn_pos_*` | f32 | position du set | probable |
| +0x60/+0x64/+0x68 | `TObjBase` | `angle_x`, `angle_y`, `angle_z` | u32 | angles BAMS (0x10000 = 360°) | certain (y) |
| +0x6C..+0x74 | `TObjBase` | `scale_*` | f32 | | probable |
| +0x84 | `TObjBase` | `set_entry` | ptr | entrée de set d'origine | probable |
| +0x88 | `TObjColli` | `event_id` | u32 | | certain |
| +0xD4 | `TObjColli` | `acting_player_id` | u16 | | probable |
| +0xDC/+0xE0 | `TObjColli` | `collision_spheres`, `collision_sphere_count` | | sphères de touche | probable |
| +0xE8/+0xEC | `TObjMotion` | `motion_ctrl_flags`, `motion_flags` | u32 | | probable |
| +0xF0/+0xF8/+0x100 | `TObjMotion` | `motion_index`, `motion_frame`, `motion_speed` | u16, f32, f32 | animation courante | probable |
| +0x110 | `TObjMotion` | `motion_table` | ptr | | probable |
| +0x158..+0x160 | `TObjAction` | `move_origin_*` | f32 | dernière position sûre au sol | probable |
| +0x164..+0x16C | `TObjAction` | `dest_*` | f32 | destination de déplacement | probable |
| +0x184 | `TObjAction` | `stats` | ptr | stats de bataille ; chez le joueur, pointe vers +0xC00 | certain (pointeur) |
| +0x198/+0x19A | `TObjAction` | `max_hp`, `max_tp` | u16 | | probable |
| +0x1A2..+0x1B4 | `TObjAction` | `base_atp` … `cur_lck` | s16 | ATP, EVP, DFP, ATA, LCK de base et courants | probable |
| +0x1B6 | `TObjAction` | `killer_entity_id` | u16 | 6x89 | certain |
| +0x1CA..+0x1D2 | `TObjAction` | `efr`, `eth`, `eic`, `edk`, `elt` | s16 | résistances | probable |
| +0x1D4 | `TObjAction` | générateur aléatoire | `PSOV2Encryption` | §7, piège | prouvé (`entity_rand_float`) |
| +0x2BC | `TObjAction` | `attribute_flags` | u32 | bit 4 = « machine » (choc au lieu de paralysie) | probable |
| +0x2C0..+0x2F8 | `TObjAction` | statuts : `permanent_`, `temporary_`, `attack_`, `defense_`, `stun_status_*` | {type ; mult ; images} | | probable |
| +0x308 | `TObjAction` | `player_type` | s16 | 1 local, 2 distant, 3 PNJ $npc, 6 PNJ de quête | probable |
| +0x30A | `TObjAction` | `phase` | u16 | état courant de la machine d'états | probable |
| +0x318..+0x320 | `TObjAction` | `velocity_*` | f32 | | certain (x) |
| +0x324..+0x32C | `TObjAction` | `center_point` | f32 | point visé | probable |
| +0x330 | `TObjAction` | PV courants (`amount`, alias `current_hp`) | u16 | 6x2F | certain |
| +0x332 | `TObjAction` | `current_tp` | u16 | | probable |
| +0x334 | `TObjAction` | `target` | `TObjAction *` | cible | certain |
| +0x33C/+0x340 | `TObjAction` | `bp_attack`, `bp_resist` | ptr | paramètres de bataille (`BattleParamEntry`) | probable |
| +0x34C | `TObjAction` | `sent_status_bits` | u32 | statuts déjà envoyés | probable |

## 6. `entity_flags` (+0x34)

Bits lus dans les corps prouvés de `tests/mwshc/units/TObjAction_8C043774.cpp` (sauf mention).

| Bit | Sens | Posé par | Niveau |
|---|---|---|---|
| 0x1 | poison | 8C046A14 `TObjAction_inflict_poison` | prouvé |
| 0x2 | paralysie | 8C046AD8 `TObjAction_inflict_paralysis` | prouvé |
| 0x4 | choc | 8C046F74 `TObjAction_inflict_shock` | prouvé |
| 0x8 | ralentissement | 8C046BE8 `TObjAction_inflict_slow` | prouvé |
| 0x10 | confusion | 8C046CE0 `TObjAction_inflict_confusion` | prouvé |
| 0x20 | gel | 8C046DC8 `TObjAction_inflict_freeze` | prouvé |
| 0x3F | masque des statuts (copié dans `sent_status_bits`) | | prouvé |
| 0x40 | immunité : `check_status_immunity` efface tout | 8C0457E0 `TObjAction_check_status_immunity` | prouvé (lecture) |
| 0x100 | coup raté (image courante) | 8C04649C `TObjAction_roll_hit` | prouvé |
| 0x200 | touché (image courante) | 8C0477B8 `TObjAction_take_physical_damage` | prouvé |
| 0x400 | avec 0x200 : touché fort (0x600) | idem | prouvé (valeur) ; sens probable |
| 0x800 | **mort** | idem, 8C047E80 `TObjAction_receive_attack` | prouvé ; sens certain (`revive` l'efface) |
| 0x1000 | ennemi : sans cible / provoqué | ennemis de meute | probable |
| 0x4000 | étourdi | 8C047794 `TObjAction_inflict_stun` | prouvé |
| 0x800000 | posé par la gravité (au sol ?) | 8C04A798 `entity_apply_gravity_and_land` | prouvé (valeur) ; sens hypothèse |
| 0x1000000 | immunité aux statuts paralysie/choc | | prouvé (lecture) ; sens probable |
| 0x2000000 | pas d'effet visuel ni de son (entité cachée) | | prouvé (lecture) ; sens probable |
| 0x4000000 | invincible : `take_physical_damage` rend 0 | | prouvé (lecture) |
| 0x10000000 / 0x20000000 / 0x40000000 | catégorie joueur / ennemi / objet | `entity_assign_id` | prouvé |

## 7. Vtable de `TObjAction` (base des joueurs et des ennemis)

C'est la table la plus utile pour un patch : les joueurs (8C26C83C (`TObjPlayer`), 87 slots) et les
ennemis (8C26C4FC (`TObjEnemy`), 89 slots) en héritent. Colonne « Surcharges » : nombre
d'implémentations différentes dans les 144 vtables descendantes (lu dans l'image ; script
`../scratch/p138/lot3/jeu/overrides.py`). Noms de slot :
`symbols/slot-names.csv` (probable). « prouvé » = corps de base identique à l'octet ; « near » = preuve
à quelques octets près, non prouvée. Colonne « Octets » : distance jusqu'à la fonction suivante de
`symbols/functions.csv` (code, pool et bourrage : la place disponible pour un remplacement sur place).

| Slot | Offset | Impl. de base | Rôle | Octets | Preuve | Surcharges |
|---:|---|---|---|---:|---|---:|
| 0 | +0x008 | 8C043A3C `TObjAction_dtor` | destructeur | 68 | prouvé | 144 |
| 1 | +0x00C | 8C0111C4 `TObject_run_task` | tâche par image (run_task) | 4 | prouvé | 69 |
| 2 | +0x010 | 8C0111C8 `TObject_render` | rendu | 4 | prouvé | 69 |
| 3 | +0x014 | 8C0111CC `TObject_render_shadows` | rendu des ombres | 4 | prouvé | 26 |
| 4 | +0x018 | 8C033470 `TObject_log` | journal de débogage | 12 | prouvé | 0 |
| 5 | +0x01C | 8C0104FC `TObjBase_set_state` | changer d'état (vide) | 4 | prouvé | 16 |
| 6 | +0x020 | 8C01D694 `TObjBase_init_from_set_entry` | init depuis l'entrée de set (id, position, angle) | 148 | prouvé | 0 |
| 7 | +0x024 | 8C043A80 `TObjAction_reset` | remise à zéro (PV = max…) | 348 | prouvé | 1 |
| 8 | +0x028 | 8C010500 `TObjBase_v08` | vide | 4 | prouvé | 0 |
| 9 | +0x02C | 8C010504 `TObjBase_editor_apply_params` | éditeur : appliquer les paramètres | 4 | prouvé | 8 |
| 10 | +0x030 | 8C01345C `TObjAction_get_effect_pos` | point d'effet (position des effets) | 12 | prouvé | 1 |
| 11 | +0x034 | 8C01D3B0 `TObjBase_is_in_view` | visible à l'écran | 276 | prouvé | 0 |
| 12 | +0x038 | 8C01D4C4 `TObjBase_is_in_view_range` | dans la distance d'affichage | 292 | prouvé | 0 |
| 13 | +0x03C | 8C010510 `TObjBase_get_name` | nom | 4 | prouvé | 4 |
| 14 | +0x040 | 8C0104F0 `TObjColli_on_player_action` | action d'un joueur sur l'objet | 12 | prouvé | 1 |
| 15 | +0x044 | 8C04AC84 `TObjAction_add_exp` | gagner de l'expérience | 40 | prouvé | 1 |
| 16 | +0x048 | 8C04ACAC `TObjAction_remove_exp` | perdre de l'expérience | 32 | prouvé | 0 |
| 17 | +0x04C | 8C013468 `TObjAction_get_level` | niveau | 12 | prouvé | 0 |
| 18 | +0x050 | 8C043BDC `TObjAction_snap_to_floor` | recaler sur le sol | 108 | prouvé | 1 |
| 19 | +0x054 | 8C043C48 `TObjAction_snap_point_to_floor` | recaler un point sur le sol | 100 | prouvé | 1 |
| 20 | +0x058 | 8C04A850 `TObjAction_is_my_update_frame` | image de mise à jour de cette entité | 56 | prouvé | 1 |
| 21 | +0x05C | 8C013474 `TObjAction_v21` | vide | 4 | prouvé | 0 |
| 22 | +0x060 | 8C046260 `TObjAction_find_hit_sphere` | chercher la sphère touchée | 512 | prouvé | 11 |
| 23 | +0x064 | 8C04686C `TObjAction_roll_hit_from_point` | jet de touche depuis un point | 300 | prouvé | 10 |
| 24 | +0x068 | 8C0477B8 `TObjAction_take_physical_damage` | subir des dégâts physiques | 1524 | prouvé | 17 |
| 25 | +0x06C | 8C047E80 `TObjAction_receive_attack` | recevoir une attaque | 4352 | prouvé | 12 |
| 26 | +0x070 | 8C048F80 `TObjAction_receive_player_attack` | recevoir une attaque de joueur | 6168 | prouvé | 10 |
| 27 | +0x074 | 8C047DAC `TObjAction_apply_knockback` | recul | 212 | prouvé | 9 |
| 28 | +0x078 | 8C046460 `TObjAction_try_hit` | essayer de toucher | 60 | prouvé | 8 |
| 29 | +0x07C | 8C04649C `TObjAction_roll_hit` | jet de touche | 184 | prouvé | 8 |
| 30 | +0x080 | 8C046554 `TObjAction_show_miss_at_sphere` | « MISS » sur une sphère | 36 | prouvé | 0 |
| 31 | +0x084 | 8C046578 `TObjAction_show_miss_text` | texte « MISS » | 132 | prouvé | 0 |
| 32 | +0x088 | 8C0465FC `TObjAction_show_damage_number` | nombre de dégâts | 132 | prouvé | 0 |
| 33 | +0x08C | 8C046680 `TObjAction_show_hp_text` | texte PV | 120 | prouvé | 0 |
| 34 | +0x090 | 8C0466F8 `TObjAction_show_tp_text` | texte PT | 120 | prouvé | 0 |
| 35 | +0x094 | 8C046770 `TObjAction_show_meseta_text` | texte meseta | 132 | prouvé | 0 |
| 36 | +0x098 | 8C0467F4 `TObjAction_show_exp_text` | texte expérience | 120 | prouvé | 0 |
| 37 | +0x09C | 8C013434 `TObjAction_search_target` | chercher une cible | 4 | prouvé | 23 |
| 38 | +0x0A0 | 8C0133F8 `TObjAction_has_no_target` | sans cible | 16 | prouvé | 0 |
| 39 | +0x0A4 | 8C04555C `TObjAction_is_target_in_attack_range` | cible à portée d'attaque | 644 | prouvé | 8 |
| 40 | +0x0A8 | 8C013418 `TObjAction_was_missed` | a été raté | 12 | prouvé | 3 |
| 41 | +0x0AC | 8C013428 `TObjAction_was_hit` | a été touché | 12 | prouvé | 0 |
| 42 | +0x0B0 | 8C01343C `TObjAction_is_dead` | est mort | 12 | prouvé | 0 |
| 43 | +0x0B4 | 8C0133EC `TObjAction_is_fleeing` | fuit | 12 | prouvé | 0 |
| 44 | +0x0B8 | 8C045908 `TObjAction_update_poison` | mise à jour poison | 248 | prouvé | 1 |
| 45 | +0x0BC | 8C045A00 `TObjAction_update_paralysis` | mise à jour paralysie | 416 | prouvé | 9 |
| 46 | +0x0C0 | 8C045BA0 `TObjAction_update_slow` | mise à jour ralentissement | 204 | prouvé | 1 |
| 47 | +0x0C4 | 8C045C6C `TObjAction_update_confusion` | mise à jour confusion | 200 | prouvé | 1 |
| 48 | +0x0C8 | 8C045D34 `TObjAction_update_freeze` | mise à jour gel | 180 | prouvé | 10 |
| 49 | +0x0CC | 8C045DE8 `TObjAction_update_shock` | mise à jour choc | 256 | prouvé | 3 |
| 50 | +0x0D0 | 8C045EE8 `TObjAction_update_attack_status` | mise à jour statut d'attaque (Shifta/Jellen) | 480 | prouvé | 1 |
| 51 | +0x0D4 | 8C0460C8 `TObjAction_update_defense_status` | mise à jour statut de défense (Deband/Zalure) | 408 | prouvé | 1 |
| 52 | +0x0D8 | 8C0457E0 `TObjAction_check_status_immunity` | immunité aux statuts | 296 | prouvé | 0 |
| 53 | +0x0DC | 8C046A14 `TObjAction_inflict_poison` | infliger poison | 196 | prouvé | 8 |
| 54 | +0x0E0 | 8C046AD8 `TObjAction_inflict_paralysis` | infliger paralysie | 272 | prouvé | 8 |
| 55 | +0x0E4 | 8C046BE8 `TObjAction_inflict_slow` | infliger ralentissement | 248 | prouvé | 8 |
| 56 | +0x0E8 | 8C046CE0 `TObjAction_inflict_confusion` | infliger confusion | 232 | prouvé | 8 |
| 57 | +0x0EC | 8C046DC8 `TObjAction_inflict_freeze` | infliger gel | 428 | prouvé | 8 |
| 58 | +0x0F0 | 8C046F74 `TObjAction_inflict_shock` | infliger choc | 340 | prouvé | 8 |
| 59 | +0x0F4 | 8C0470C8 `TObjAction_clear_status_effects` | effacer les statuts | 448 | prouvé | 8 |
| 60 | +0x0F8 | 8C047288 `TObjAction_apply_attack_status` | appliquer un statut d'attaque | 356 | prouvé | 2 |
| 61 | +0x0FC | 8C0473EC `TObjAction_apply_defense_status` | appliquer un statut de défense | 292 | prouvé | 2 |
| 62 | +0x100 | 8C047510 `TObjAction_cure_poison` | soigner poison | 72 | prouvé | 0 |
| 63 | +0x104 | 8C047558 `TObjAction_cure_paralysis` | soigner paralysie | 108 | prouvé | 0 |
| 64 | +0x108 | 8C0475C4 `TObjAction_reset_all_status` | remettre tous les statuts | 464 | near | 0 |
| 65 | +0x10C | 8C047794 `TObjAction_inflict_stun` | infliger étourdissement | 36 | prouvé | 0 |
| 66 | +0x110 | 8C013408 `TObjAction_ai_idle` | IA : repos | 4 | prouvé | 14 |
| 67 | +0x114 | 8C01340C `TObjAction_ai_move` | IA : déplacement | 4 | prouvé | 13 |
| 68 | +0x118 | 8C013410 `TObjAction_ai_attack` | IA : attaque | 4 | prouvé | 9 |
| 69 | +0x11C | 8C013414 `TObjAction_on_miss` | sur raté | 4 | prouvé | 27 |
| 70 | +0x120 | 8C013424 `TObjAction_on_hit` | sur touché | 4 | prouvé | 33 |
| 71 | +0x124 | 8C013438 `TObjAction_on_death` | sur mort | 4 | prouvé | 36 |
| 72 | +0x128 | 8C013478 `TObjAction_revive` | réanimer (PV/PT = max) | 52 | prouvé | 1 |
| 73 | +0x12C | 8C0134AC `TObjAction_set_technique_level` | niveau de technique | 4 | prouvé | 1 |
| 74 | +0x130 | 8C0134B0 `TObjAction_pick_up_item` | ramasser un objet | 4 | prouvé | 1 |
| 75 | +0x134 | 8C0134B4 `TObjAction_v75` | vide | 4 | prouvé | 1 |
| 76 | +0x138 | 8C0134B8 `TObjAction_get_node_point` | point d'un nœud du modèle | 4 | prouvé | 2 |
| 77 | +0x13C | 8C0134BC `TObjAction_v77` | vide | 4 | prouvé | 0 |
| 78 | +0x140 | 8C0134C0 `TObjAction_process_attack_hits` | traiter les coups portés | 4 | prouvé | 1 |
| 79 | +0x144 | 8C0134C4 `TObjAction_v79` | inconnu (18 octets de code) | 24 | prouvé | 1 |
| 80 | +0x148 | 8C0134DC `TObjAction_recalc_stats` | recalculer les stats | 4 | prouvé | 1 |
| 81 | +0x14C | 8C02CC5C `TObjAction_send_state_update` | envoyer l'état (réseau) | 4 | prouvé | 1 |
| 82 | +0x150 | 8C0134E0 `TObjAction_charge_photon_blast` | charger la jauge PB | 4 | prouvé | 1 |
| 83 | +0x154 | 8C0134E4 `TObjAction_drain_photon_blast` | vider la jauge PB | 4 | prouvé | 1 |
| 84 | +0x158 | 8C0134E8 `TObjAction_add_photon_chain` | chaîne de Photon | 4 | prouvé | 1 |
| 85 | +0x15C | 8C0134EC `TObjAction_send_status_change` | envoyer un changement de statut | 4 | prouvé | 1 |

Lecture : beaucoup de slots de base font 4 octets (`rts ; nop`). Ce sont des crochets vides que
`TObjPlayer` ou `TObjEnemy` remplissent (slots 37, 66 à 85). Les slots 30 à 36, 38, 41 à 43, 52 et
62 à 65 ne sont jamais surchargés : patcher le corps de base touche **toutes** les entités.

Chaîne d'un coup de joueur sur un ennemi (détail : `docs/arch/34-combat.md`) :

```
joueur : process_attack_hits (slot 78, impl. TObjPlayer)
└─ pour chaque cible touchée (≤ 10) : get_entity_by_id
   ├─ slot 26 receive_player_attack (effets spéciaux d'arme)
   │   └─ slot 24 take_physical_damage → PV +0x330 ; entity_flags 0x200 / 0x800
   │       └─ slot 81 send_state_update (ennemi : 6x0A)
   ├─ slot 27 apply_knockback
   └─ slots 28/29 try_hit / roll_hit (ATA − 0.2 × EVP, tirage entity_rand_float)
```

## 8. Fonctions communes de déplacement et de hasard

Toutes prouvées dans `tests/mwshc/units/TObjAction_8C043774.cpp` (sauf mention). Elles servent aux
IA d'ennemis et au joueur.

| Adresse | Nom | Rôle |
|---|---|---|
| 8C04ADF8 | `entity_rand_float` | [0 ; 1) : `rand()` si la séquence courante vaut 15 (hors ligne), sinon générateur de l'entité (+0x1D4, `PSOV2Encryption_next`) |
| 8C05BC44 | `entity_rand_range` | a + (b − a) × `entity_rand_float` (prouvé, `tests/mwshc/units/TObjEneBm3FlyNest.cpp`) |
| 8C043D18 | `entity_compute_derived_stats` | PV/PT max et stats dérivées ; 10 appelants |
| 8C043CAC | `entity_compute_center_point` | point visé +0x324 = position + demi-hauteur |
| 8C04421C | `entity_distance_to_entity` | vecteur et distance ; 1e8 si cible nulle |
| 8C044198 | `entity_distance_to_player_id` | idem vers un joueur présent sur l'étage |
| 8C044284 | `entity_turn_toward_destination` | tourne `angle_y` vers `dest_*` |
| 8C04467C | `entity_set_xz_velocity_toward` | vitesse vers un point |
| 8C0447E4 | `entity_move_with_floor` | applique la vitesse puis cherche le sol |
| 8C04A798 | `entity_apply_gravity_and_land` | gravité (−0.10889 par image) et atterrissage |
| 8C052350 | `entity_find_floor` | cherche le polygone de sol sous l'entité (prouvé, `tests/mwshc/units/entity_8C052350.cpp`) |
| 8C01D728 | `get_entity_room_id` | salle de l'entité ; 0 en ville (prouvé, `tests/mwshc/units/gap_8C01D728.cpp`) |

## 9. Sous-documents

| Doc | Sujet | Entrées principales |
|---|---|---|
| `docs/arch/31-joueurs.md` | joueurs : `TObjPlayer`, stats, niveau, 23 phases, déplacement, motions, local et distants, mort et réanimation, fichier de personnage | 8C01E790 `TObjPlayer_create`, 8C1E92F4 `player_phase_dispatch`, 8C024C88 `player_apply_level_ups` |
| `docs/arch/32-ennemis.md` | ennemis : hiérarchie, tables de création par zone, BattleParam, deux machines d'états, mort, butin, synchro | 8C012008 `TObjEnemy_ctor`, 8C09E20C `floor_create_enemy_sets`, 8C179A10 `battle_param_load` |
| `docs/arch/33-objets.md` | ItemData, `TItem*`, inventaire, banque, ItemPMT, largage, boutiques, tekker | 8C0735E4 `TItem_ctor`, 8C1583D4 `item_pmt_load`, 8C219B04 `item_drop_generate_enemy_item` |
| `docs/arch/34-combat.md` | dégâts, précision, critique, statuts, spéciaux d'arme, techniques, Photon Blast | 8C0477B8 `TObjAction_take_physical_damage`, 8C0ADF80 `tech_get_level_params` |
| `docs/arch/35-cartes.md` | zones, chargement d'étage, placements, objets de carte, portes, téléporteurs, collisions, PNJ de la ville | 8C0E7984 `area_dispatch_init`, 8C09DAA4 `TSetManager_run_task`, 8C03D2A8 `switch_flag_set` |
| `docs/arch/36-quetes.md` | machine virtuelle de quête : table de 512 opcodes, registres, fils, chargement .bin/.dat | 8C16C658 `quest_thread_execute`, 8C173400 `quest_script_create` |
| `docs/arch/37-menus.md` | fenêtres, menus, texte et codes d'échappement, HUD, chat, écrans `TAd*` | 8C1BF2CC `TWindowCtrlMain_run_task`, 8C0DD274 `TWindowCtrl_update_hud_windows`, 8C04B5AC `draw_text` |

## 10. Globales de partie

| Adresse | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| 8C42D600 | `game_mode` | | mode de la boucle principale (15 hors ligne, 16 en ligne) | probable |
| 8C2EECB0 | `game_mode_table` | `GameModeEntry[29]` | {init ; boucle ; fin} par mode | analyse certaine |
| 8C4ED300 | `is_in_quest` | u32 | 1 pendant une quête | analyse (prouvé : écrit par `game_mode_online_start_quest`) |
| 8C4E8D88 | `should_leave_game` | u32 | 1 → retour au lobby | idem |
| 8C4809C0 | `area_dispatch` | `s32[7]` | étage courant, suivant, variante (35-cartes) | probable |
| 8C45C904 | `current_floor` | u32 | étage courant | probable |
| 8C45C908 | `current_map_variation` | u32 | variante de carte | probable |
| 8C4F23C0 | `map_variations` | `u32[18][2]` | variante par étage | probable |
| 8C480EC0 | `difficulty` | u32 | 0 Normal, 1 Hard, 2 Very Hard, 3 Ultimate | probable |
| 8C428D60 | `section_id` | u32 | Section ID de la partie (commande 64) | probable |
| 8C42D820 | `battle_mode` | u32 | mode bataille (commande 64) | probable |
| 8C527F48 | `challenge_mode` | u32 | mode challenge (commande 64) | probable |
| 8C527F40 | `challenge_mode_ctrl` | u32 | `TChallenge` actif | probable |
| 8C428D44 | `frame_counter` | u32 | images depuis l'entrée dans le mode | probable |
| 8C30BC48 | `offline_start_area` | s32 | étage de départ hors ligne (−1 = aucun) | probable |
| 8C45C9C8 | `main_task` | `TMainTask` | racine des tâches (lot 1) | analyse |

Les valeurs `difficulty`, `section_id`, `battle_mode` et `challenge_mode` viennent de la commande 64
du serveur, copiées par 8C019888 `TLobby_on_recv_start_game` (prouvé, `tests/mwshc/units/TLobby.cpp` ;
lot 2).

## 11. Points d'accroche

| But | Où | Comment | Niveau |
|---|---|---|---|
| Changer un comportement commun à tous les joueurs et ennemis | vtable 8C26D23C (`TObjAction`) (§7) | réécrire le mot du slot (vtable + 8 + 4n) **dans chaque vtable fille** qui ne surcharge pas, ou patcher le corps de base | analyse certaine |
| Changer un comportement d'une seule classe | sa vtable (`symbols/vtables.csv`) | remplacer le mot du slot ; la nouvelle fonction suit l'ABI mwshc (`this` en r4) | analyse certaine |
| Ajouter une initialisation de partie | tables 8C31BC48 / 8C313BE8 (§4) | remplacer une paire vide ou un `*_stub` ; ou rallonger : la taille est un immédiat dans l'appel (`0x108`, `0x118`) | analyse certaine (taille lue dans les preuves) |
| Exécuter du code à chaque image de jeu | 8C11523C `game_mode_online_frame` / 8C0E7C9C `game_mode_offline_frame` | détourner un appel existant (ex. `vmu_lcd_update`) vers une enveloppe | prouvé (corps) |
| Agir au changement d'étage | 8C115660 `game_mode_online_change_floor` | détourner `online_floor_change_stub` (appel vide prévu à cet endroit) | prouvé (corps) ; stub : analyse |
| Agir en début de partie | 8C114FA4 `game_mode_online_init` | `game_mode_init_hook_stub` (appel vide, aussi dans le mode hors ligne) | prouvé (corps) |
| Trouver une entité par id | 8C0540E0 `get_entity_by_id` | appel direct, r4 = id, retour r0 | prouvé |
| Tous les joueurs | 8C02A94C `player_array_for_each` | r4 = rappel | prouvé |
| Ajouter un opcode de quête | table d'opcodes 8C3235C8 (512 paires {décodeur ; gestionnaire}) | entrée vide F8BC–F8FF ; détail `docs/arch/36-quetes.md` | analyse certaine |
| Ajouter ou remplacer un ennemi dans une zone | tables de création 8C2FA308 | `docs/arch/32-ennemis.md` | analyse certaine |
| Joueur local | `player_array[local_slot]` (8C42D92C, 8C428D48) | lecture directe | analyse certaine |

## 12. Pièges

- **Zone gardée 8C004000..8C007FFF** (8C004000 `low_ram_guard`) : elle doit rester entièrement à
  zéro. 8C01E790 `TObjPlayer_create`, 8C1630BC `item_system_init` et d'autres bouclent à l'infini si
  un mot n'est pas nul ; 8C172808 `qop_F8B6_check_for_hacking` le signale aux quêtes. N'y loge aucun
  patch (détails : `docs/arch/31-joueurs.md`, `docs/arch/33-objets.md`).
- **Nom de fichier de preuve ancien** : 8C26D6EC est la base `TObjColli` (`symbols/vtables.csv` corrigé
  en phase 139) ; sa preuve garde le nom `tests/mwshc/units/THunterGuildSeqOnlineTask_8C052214.cpp`.
- **Liste triée sans borne** : 8C054178 `entity_list_insert` ne vérifie pas la capacité (396
  entrées). Un patch qui crée beaucoup d'entités écrase 8C478370 `entity_count` et la suite.
- **Identifiants synchronisés** : les ids d'ennemis et d'objets sont attribués dans l'ordre des sets.
  Les autres consoles attribuent les mêmes. Créer ou supprimer un ennemi localement décale tous les
  ids suivants et désynchronise la partie. Un id en double est refusé en silence par
  `entity_list_insert`.
- **Hasard synchronisé** : en ligne, 8C04ADF8 `entity_rand_float` tire dans le générateur propre à
  l'entité (+0x1D4). Un tirage de plus côté client décale la suite de tirages de cette entité par
  rapport aux autres consoles. Hors ligne (séquence 15), c'est `rand()`.
- **Changement d'étage** : toutes les tâches meurent sauf les joueurs (détachés puis rattachés à
  `tl_03`). Un objet patché qui doit survivre doit être rattaché ailleurs que dans `main_task`
  (par exemple `tl_su`, comme `TLobby`).
- **Slots vides partagés** : plusieurs slots de base font 4 octets (`rts ; nop`) et sont souvent
  pointés par des dizaines de vtables. Patcher le corps vide touche toutes ces classes. Patcher le
  mot de la vtable ne touche qu'une classe.
- **Nom de slot ≠ nom de méthode** : un nom `TObjAction_xxx` désigne le corps de base. Les filles ont
  leur propre corps (`TObjPlayer_v80`…). Voir `symbols/method-names.csv` colonnes `class` et `slot`.
- **`entity_list_count`** (8C47837C) compte les **objets** (id ≥ 0x4000), pas toute la liste.
- **Flottants** : positions, vitesses, multiplicateurs de statut sont en `f32`. Le code de jeu tourne
  en simple précision (FPSCR.PR = 0) ; voir `docs/62-fpscr-render.md` et [40-patch-sh4.md](40-patch-sh4.md).
- **Mode hors ligne et en ligne** : deux jeux de fonctions presque jumelles (`game_mode_offline_*`,
  `game_mode_online_*`). Un patch de boucle doit souvent toucher les deux.

## 13. Modifier X → regarder Y

| Modifier | Regarder |
|---|---|
| un comportement commun joueur/ennemi (statuts, coups, mort) | §7 vtable 8C26D23C (`TObjAction`) ; `tests/mwshc/units/TObjAction_8C043774.cpp` |
| trouver une entité par son id réseau | 8C0540E0 `get_entity_by_id` ; §3 |
| ajouter un système initialisé à chaque partie | tables 8C31BC48 (en ligne) et 8C313BE8 (hors ligne), §4 |
| ce qui se passe au changement d'étage | 8C115660 `game_mode_online_change_floor` ; `docs/arch/35-cartes.md` |
| la boucle par image du jeu | 8C11523C `game_mode_online_frame`, 8C0E7C9C `game_mode_offline_frame` |
| courbe d'expérience, stats par niveau | `docs/arch/31-joueurs.md` (table 8C32A148 `player_level_deltas`) |
| stats d'un ennemi (PV, ATP, EXP) | 8C179A10 `battle_param_load` ; `docs/arch/32-ennemis.md` |
| formule des dégâts, précision | 8C0477B8 `TObjAction_take_physical_damage`, 8C04649C `TObjAction_roll_hit` ; `docs/arch/34-combat.md` |
| stats, prix, taux de largage d'un objet | fichiers du disque ItemPMT/ItemPT ; 8C1583D4 `item_pmt_load` ; `docs/arch/33-objets.md` |
| un opcode de quête | table 8C3235C8 ; 8C16C658 `quest_thread_execute` ; `docs/arch/36-quetes.md` |
| le HUD ou un menu | 8C0DD274 `TWindowCtrl_update_hud_windows` ; `docs/arch/37-menus.md` |
| la difficulté, la Section ID | 8C480EC0 `difficulty`, 8C428D60 `section_id` |

## 14. Inconnus

- Répartition exacte des catégories d'entités entre les listes `tl_00` … `tl_07` (seul `tl_03` =
  joueurs est prouvé).
- Sens de `entity_flags` 0x400, 0x800000, 0x1000 hors meutes ; slot 79 de `TObjAction` (18 octets).
- Constructeurs de `TObjColli` (8C052214) et `TObjMotion` (8C01C488) : analyse seulement ;
  `TObjAction_ctor` (8C043774) non prouvé.

## 15. Auto-contrôle (graine 2026)

20 citations `adresse nom` tirées au hasard dans ce document (Python `random.seed(2026)`), relues
contre l'image, `symbols/` et les preuves :

- Tables d'init (lignes 0, 3 et 22 de la table 8C31BC48) : 3/3 conformes à la lecture de l'image.
- Slots de `TObjAction` (13 tirages : `roll_hit`, `is_dead`, `update_paralysis`, `v79`, `ai_move`,
  `set_technique_level`, `inflict_confusion`, `v21`, `apply_attack_status`, `inflict_paralysis`,
  `is_target_in_attack_range`, `reset_all_status`, `receive_player_attack`) : adresses, tailles et
  preuves conformes. Exemples relus : `TObjAction_is_dead` rend `entity_flags & 0x800`
  (`tests/mwshc/units/TObjAction_8C012008.cpp`) ; `ai_move` est un corps vide
  (`tests/mwshc/families_p9.cpp`).
- `get_entity_by_id` (2 tirages) : corps relu (`tests/mwshc/units/entity.cpp`) : conforme.
- `difficulty`, `section_id` : conformes à `symbols/globals.csv` (niveau probable, gardé).

Résultat : **20/20 conformes**, 0 correction.
