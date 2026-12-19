# 35 — Cartes et zones : chargement, placements, objets de carte, collisions

_Lot 3 de la phase 138 (US3, `specs/137-arch-1/`). Sous-document de [30-jeu.md](30-jeu.md)._
_Rédigé le 2026-12-11. Lecture seule : rien dans `symbols/`, `tests/` ni `build/` n'a changé._

Ce document dit où vivent les cartes du jeu : numéro de zone, fichiers chargés, placements
d'objets et d'ennemis, objets de carte (portes, clés, téléporteurs, boîtes, pièges, capteurs),
drapeaux d'interrupteur, événements de placement, collisions et PNJ de la ville. Il vise un agent
qui veut patcher le binaire `1ST_READ` chargé en 8C010000.

Renvois :
- moteur (tâches `TObject`, tas, GD-ROM, PRS, GSL bas niveau) : [10-moteur.md](10-moteur.md) (lot 1) ;
- réseau (envoi des sous-commandes 6x, table des traitants) : [20-reseau.md](20-reseau.md) (lot 2) ;
- ennemis (classes, IA, dégâts) : [32-ennemis.md](32-ennemis.md) ; objets ramassables et boîtes :
  [33-objets.md](33-objets.md) ; quêtes (machine virtuelle, `qop_`) : [36-quetes.md](36-quetes.md) ;
  fenêtres et radar : [37-menus.md](37-menus.md).

### Niveaux de certitude employés

- **prouvé** : la fonction est dans `symbols/proofs.csv` ; son source mwshc est identique à
  l'octet. Le *code* est alors sûr. Le *rôle* (le nom) garde le niveau de `symbols/` (colonne
  `confidence` de `build/src/index.csv`) : `certain`, `probable` ou `speculative`.
- **analyse certaine** : lu dans le code ou dans une table du binaire, sans doute possible.
- **probable**, **hypothèse** : comme dans les règles communes.

Sauf mention contraire, chaque fonction citée ici a été vérifiée dans `symbols/proofs.csv` : son code
est **prouvé**. Seule `8C042550` `find_floor_below_point` (trou non prouvé) fait exception.

Aucun fait de ce document ne vient des dumps RAM.

---

## 1. Rôle du sous-système

1. Garder le numéro d'**étage** courant (`current_floor`) et en déduire la **zone** (carte réelle).
2. Au changement d'étage : détruire les tâches de l'étage, appeler la fonction `release` de
   l'ancienne zone, puis la fonction `init` de la nouvelle (table `area_table`).
3. Charger les fichiers de la carte : collision `c.rel`, géométrie `n.rel`, `t.rel`, `.tam`,
   objets directs `d.rel`, placements `d.dat`.
4. Charger, au début de la session, les **placements** de tous les étages (`o.dat` objets,
   `e.dat` ennemis, `.evt` événements).
5. Créer les objets et les ennemis de l'étage à partir des placements et des **tables de
   création** par zone.
6. Faire vivre les objets de carte : drapeaux d'interrupteur, portes, téléporteurs, événements de
   placement (vagues d'ennemis), collisions avec la carte.

---

## 2. Vocabulaire et numérotation

Trois nombres différents. Les confondre est le piège principal du sous-système.

| Terme | Où | Sens |
|---|---|---|
| étage (*floor*) | 8C45C904 `current_floor` | indice 0..0x11 du jeu en cours. Indexe les placements, les drapeaux d'interrupteur, `area_dispatch`. |
| zone (*area*, carte) | rendu par 8C032B10 `get_current_map_area` | indice dans `area_table` (CITY, FOREST01…). Indexe les tables de création et de ressources. |
| variante | 8C45C908 `current_map_variation` | indice de la paire de noms de fichiers dans `map_variations_normal` / `_ultimate`. |

Hors quête, zone = étage. En quête, la quête peut associer un étage à une autre zone :
8C032B10 `get_current_map_area` rend `quest_floor_maps[current_floor][0]` si
8C527F44 `quest_floor_maps_active` est posé, sinon `current_floor` (**prouvé**, rôle
`speculative` ; `tests/mwshc/units/current_map_area.cpp`, `build/src/game/units/current_map_area.c`).
8C032B3C `is_boss_area` rend vrai pour les zones 0xB..0xE.

### 2.1 Table des zones

`8C313A80` `area_table` : 18 entrées `AreaEntry {char *name; init; release}` de 0xC octets
(**analysis certaine** ; `symbols/data-tables.csv`, confiance `certain` ; type dans
`build/src/include/types.h`). Valeurs lues dans l'image :

| n° | nom | init | release | archive GSL | variantes (normal) |
|---:|---|---|---|---|---:|
| 0x0 | CITY | 8C122D80 `area_city_init` | 8C122E64 `area_city_release` | gsl_city.gsl | 1 |
| 0x1 | FOREST01 | 8C09D3BC `area_forest01_init` | 8C09D430 `area_forest01_release` | gsl_forest01.gsl | 1 |
| 0x2 | FOREST02 | 8C09D318 `area_forest02_init` | 8C09D38C `area_forest02_release` | gsl_forest02.gsl | 1 |
| 0x3 | CAVE1 | 8C1C5744 `area_cave1_init` | 8C1C57BC `area_cave1_release` | gsl_cave01.gsl | 6 |
| 0x4 | CAVE2 | 8C1C57EC `area_cave2_init` | 8C1C585C `area_cave2_release` | gsl_cave02.gsl | 5 |
| 0x5 | CAVE3 | 8C0D8F04 `area_cave3_init` | 8C0D8F74 `area_cave3_release` | gsl_cave03.gsl | 6 |
| 0x6 | MACHINE1 | 8C1887FC `area_machine1_init` | 8C188874 `area_machine1_release` | gsl_machine01.gsl | 6 |
| 0x7 | MACHINE2 | 8C1C5604 `area_machine2_init` | 8C1C5674 `area_machine2_release` | gsl_machine02.gsl | 6 |
| 0x8 | ANCIENT1 | 8C08BAC8 `area_ancient1_init` | 8C08BB40 `area_ancient1_release` | gsl_ancient01.gsl | 5 |
| 0x9 | ANCIENT2 | 8C1C588C `area_ancient2_init` | 8C1C58FC `area_ancient2_release` | gsl_ancient02.gsl | 5 |
| 0xA | ANCIENT3 | 8C1C56A4 `area_ancient3_init` | 8C1C5714 `area_ancient3_release` | gsl_ancient03.gsl | 5 |
| 0xB | BOSS01 | 8C122B9C `area_boss01_init` | 8C122D34 `area_boss01_release` | (vide) | 1 |
| 0xC | BOSS02 | 8C123168 `area_boss02_init` | 8C1231D8 `area_boss02_release` | (vide) | 1 |
| 0xD | BOSS03 | 8C14FC00 `area_boss03_init` | 8C14FC6C `area_boss03_release` | (vide) | 1 |
| 0xE | BOSS04 | 8C1AA7A4 `area_boss04_init` | 8C1AA7F0 `area_boss04_release` | (vide) | 1 |
| 0xF | VISUAL LOBBY | 8C129204 `area_visual_lobby_init` | 8C1292AC `area_visual_lobby_release` | (vide) | 15 |
| 0x10 | VERSUS1 | 8C256AA8 `area_versus1_init` | 8C256B08 `area_versus1_release` | gsl_versus01.gsl | 3 |
| 0x11 | VERSUS2 | 8C256A18 `area_versus2_init` | 8C256A78 `area_versus2_release` | gsl_versus02.gsl | 3 |

Sources : noms et pointeurs lus dans `build/baserom.bin` (tables `area_table`,
`8C32F8B4` `area_gsl_file_names`, `8C32FCB8` `map_variations_normal`). Les fonctions `init` et
`release` sont toutes prouvées (`tests/mwshc/units/areas_8C09D38C.cpp`,
`tests/mwshc/units/areas_8C1C5604.cpp`, etc.) ; leurs noms sont `probable`.

Autres tables indexées par la zone (toutes `certain` dans `symbols/data-tables.csv`) :

| Adresse | Nom | Contenu |
|---|---|---|
| 8C2F7920 `object_create_tables` | `CreationEntry *` × 18 | table de création des objets de carte par zone |
| 8C2FA308 `enemy_create_tables` | `CreationEntry *` × 18 | table de création des ennemis (et PNJ) par zone |
| 8C32FCB8 `map_variations_normal` | `MapVariationList` × 18 | {paires de noms, nombre} |
| 8C32FEB8 `map_variations_ultimate` | `MapVariationList` × 18 | idem en Ultimate |
| 8C32FA78 `map_file_names_normal` | `MapFileNamePair` × 72 | {base, variante} : `map_forest01`… |
| 8C3081D8 `area_se_bank_names` | `char *` × 16 | banques `se_<zone>.mlt` |
| 8C293AD6 `area_footstep_sounds` | `AreaSoundConfig` × 18 | son de pas par zone (adresse alignée sur 2) |
| 8C28FC28 `area_direct_compile_buffer_sizes` | `u32[18]` | taille du tampon `d.rel` par zone (globale `probable`) |

Deux tables de paires {chargement, libération} par zone ne sont pas nommées dans `symbols/` :
`8C2F8CA8` (ressources des objets, lue par 8C033F14 `area_load_object_assets`) et `8C2FA8F4`
(ressources des ennemis, lue par 8C03C730 `area_load_enemy_assets`). Chaque entrée pointe sur une
liste de paires terminée par 0 (**analyse certaine**, lu dans l'image et dans
`build/src/game/units/areas_8C033F14.c`). Exemple, zone 1 (liste `8C2F7FD8`) :
`quest_data_create_for_area`, `TObjDoor_load_assets`, `TKomorebi_load_assets`,
`TButterfly_load_assets`, `TObjDoorKey_load_assets`… Les entrées 0xB et 0xC partagent la même
liste.

---

## 3. Schémas d'appel

### 3.1 Début de partie et changement d'étage

```
en ligne : commande 64 (début de partie)
  8C02E098 cmd_64_handler            recopie 0x80 octets dans floor_change_packet (8C43B9F0)
  8C019888 TLobby_on_recv_start_game local_slot, leader_slot, difficulty, section_id...
     area_dispatch_set_floor(area_dispatch, 0, 0) ; request_floor_change()

hors ligne : 8C0E7AB4 game_mode_offline_init
     map_variations_randomize() ; area_dispatch_init(area_dispatch)

chaque image : 8C11523C game_mode_online_frame / 8C0E7C9C game_mode_offline_frame
  si floor_change_requested() :
     8C115660 game_mode_online_change_floor / 8C0E7FE4 game_mode_offline_change_floor
       joueurs détachés vers un TObject temporaire sur la pile
       TMainTask_tl_delete_children(&main_task)    (toutes les tâches de l'étage)
       8C0E792C area_dispatch_release              -> area_table[ancienne zone].release()
       texture_cache_garbage_collect ; 8C1A1E20 TMapCsnCtrl_create ; quad_sprites_create_all
       8C18A208 TLoadCtrl_create_for_mode(2)       (écran de chargement)
       [en ligne, transition de type 2 = sortie du lobby]
          ids d'entités remis (0x1000 ennemis, 0x4000 objets)
          8C1AA1A4 memcpy_wrap(floor_change_packet, 0x80) -> map_variations
          call_init_table(8C31BD50, 0x40) : challenge_mode_area_init, set_data_table_reload,
             map_sets_clear, map_sets_load_all_areas, set_events_init, floor_set_flags_clear,
             shop_params_init, battle_param_load
       8C0E7984 area_dispatch_init                 -> area_table[nouvelle zone].init()
       8C1BE444 mainwarp_unlock(zone)
       8C18A2C8 TLoadCtrl_finish_for_mode
       joueurs rattachés à tl_03 ; TQuestThread_create_floor_handler
     clear_floor_change_request()
```

Sources : `build/src/game/units/str_map_visuallobby.c` (preuve
`tests/mwshc/units/game_mode_online.cpp`), `build/src/game/units/str_TFileLoading.c` (preuve
`tests/mwshc/units/str_TFileLoading.cpp`), `build/src/game/units/TLobby.c`. La table
`8C31BD50` a été lue dans l'image (**analyse certaine**).

Qui demande un changement d'étage (tous écrivent `area_dispatch` puis appellent
8C01C1D0 `request_floor_change`) :

| Appelant | Cas |
|---|---|
| 8C0895A4 `TObjAreaWarp_do_warp` | téléporteur de zone (slot 19 de `TObjAreaWarp`) |
| 8C08960C `sub6x94_handler` | un autre joueur a changé d'étage (6x94) |
| 8C019888 `TLobby_on_recv_start_game` | début de partie en ligne (étage 0) |
| 8C029900 `local_player_return_to_city` | retour à la ville (quête `qop_77_p_return_guild`, mort) |
| 8C1A97E8 `return_to_city_after_death` | retour après la mort (domaine patché par newserv : code seul) |
| 8C1924A0 `TObjLuker_warp_to_owner_floor` | téléporteur (telepipe) vers l'étage du propriétaire |
| quête (`quest_opcodes.c`) | `area_dispatch_set_floor(..., quest_registers[f], ...)` : voir [36-quetes.md](36-quetes.md) |

### 3.2 Initialisation d'une zone (exemple FOREST01)

```
8C09D3BC area_forest01_init
  snd_load_se_bank_file("se_forest2.mlt")
  8C122EC8 area_load_shared_assets
     call_init_table(8C31D7B0, 0x60)      12 paires {charge, libère} :
        camera_system_init, camera_screen_reset,
        8C03096C scene_load_area_files    (fichiers de carte, §4)
        TSceneSora_load_assets, 8C101328 TRaderMapCore_load_assets,
        8C09D824 map_d_dat_sets_init      (d.dat, §5.4)
        demo_reset_random_seed, enemy_kill_sent_flags_reset, 8C1219E4 fog_area_load,
        npc_area_state_init, quest_npc_talk_kill_id_reset, quest_col_id_counter_load_reset
     call_init_table(8C31D810, 0x20) hors zones 0 et 0xF : technique_assets_load,
        pm_mdl_load_assets, area_load_demo_camera_models, battle_param_update_difficulty
     zone 0xF : lobby_toys_load_assets
  gsl_open_archive("gsl_forest01.gsl")
  8C033EF4 current_area_load_object_assets   -> liste 8C2F8CA8[zone]
  8C03C6F0 current_area_load_enemy_assets    -> liste 8C2FA8F4[zone]
  8C013FC8 area_apply_light_params
  8C122F68 area_create_common_objects
     fog_system_create ; area_create_item_objects
     TScene_create ; TSceneSora_create ; 8C09D9FC TSetManager_create
     8C1873EC set_events_replay_pending
     TWindowCtrlMain, TWindowCtrl, TScreenFadeCtrl, TCineCtrl, TRaderMapCore,
     area_restore_player_telepipes, TNpcPlayerCtrl, TSwitch, TQuestColCtrl_create
     (+ horloge du lobby, TFootprintSpawner en BOSS01 Ultimate ou défi, tâche guilde en ville)
  gsl_close_archive ; snd_set_bgm_archive(0) ; quest_flag_set_or_send(0x14)
```

La libération fait l'inverse : 8C09D430 `area_forest01_release` → `snd_stop_bgm`,
8C03C710 `current_area_release_enemy_assets`, 8C033F3C `current_area_release_object_assets`,
8C122F18 `area_release_shared_assets`. 8C01364C `call_release_table` appelle les libérations de
la dernière à la première. Sources : `build/src/game/units/areas_8C09D38C.c`,
`build/src/game/units/areas_8C122EC8.c`, `build/src/game/units/gap_8C013620.c`. Tables
`8C31D7B0` et `8C31D810` lues dans l'image (**analyse certaine**).

La ville (8C122D80 `area_city_init`) ajoute `shop_params_update_from_player`, la table
`8C31D750` (messages de boutique), `battle_rules_reset`, `bgm_col_ctrl_create`,
`TObjCityAirCar_Ctrl` et `TQuestBgmCtrl`. BOSS02 (8C123168 `area_boss02_init`) n'ouvre pas de GSL
et ajoute `call_init_table(8C31D830, 8)` puis 8C142264 `area_boss02_create_objects`.

### 3.3 Création des objets et des ennemis de l'étage

```
TSetManager (tâche créée par area_create_common_objects ; vtable 8C270E28)
  8C09DAA4 TSetManager_run_task : appel par pointeur de méthode (__ptmf_scall) selon l'état f_0020
     état 0 : 8C09DB14 map_d_dat_sets_create
        si map_sets_flags & 1 :
           object_sets_to_world_coords ; enemy_sets_to_world_coords
           8C09E02C floor_create_object_sets(étage)  -> 8C09E134 object_set_entry_find_and_create
                                                      -> 8C09E1A8 object_create_table_find
                                                      -> CreationEntry.create(entrée + 4)
           8C09E20C floor_create_enemy_sets(étage)   -> 8C09E324 enemy_set_entry_find_and_create
                                                      -> 8C09E350 enemy_create_table_find
        conversion et résolution des entrées d.dat (bits 8 et 0x10 de map_sets_flags)
        f_0020 = 1
     état 1 : 8C09DBC8 set_manager_spawn_objects_near_camera_thunk
        -> 8C09DBD4 set_manager_spawn_objects_near_camera
           pour chaque entrée d.dat non créée dont la position est à moins de
           sqrt(CreationEntry.distance) de l'œil de la caméra : 8C09E168 object_set_entry_create
```

Source : `build/src/game/units/TSetManager.c` (preuve `tests/mwshc/units/TSetManager.cpp`). Les
deux états et leurs pointeurs (`8C30DA04`, `8C30DA10`, `8C30DA1C`, `8C30DA28`) sont donnés par les
notes de `symbols/function-names.csv` (**probable**).

Créations à la demande (pendant le jeu) :

| Fonction | Déclencheur |
|---|---|
| 8C09E3C0 `map_object_sets_spawn_group` | objets d'une salle et d'un groupe donnés |
| 8C09E4EC `object_sets_spawn_group` | idem pour un étage donné (sinon marque l'entrée) |
| 8C09E638 `map_enemy_sets_spawn_wave` | ennemis d'une salle et d'une vague (opcode 0xD des événements) |
| 8C09E8B4 `map_enemy_sets_spawn_wave_into_list` | idem, en gardant la liste (pour `TSetEvtDestroy`) |
| 8C09E76C `floor_enemy_sets_unhide` | ennemis cachés d'une salle et d'une vague (`qop_8B_unhide_ene`) |
| 8C09F0E0 `floor_restart_sets` | reprise d'une manche de combat : tout effacer et recréer |

### 3.4 Chaîne clé → drapeau → porte

```
joueur appuie sur l'action près d'une clé :
  slot 14 de TObjColli : 8C11397C TOKey_on_player_action
     player_request_phase(joueur, 0xC, angle) ; press_countdown = press_delay ; press_pending = 1
  chaque image, slot 23 : 8C113428 TOKey_update_switch
     8C1134B0 TOKey_update_switch_state : switch_on = switch_flag_is_set_current_floor(switch_id)
     quand le compte tombe sous 0 : slot 22 8C11392C TOKey_send_switch_state
        -> send_subcommand({0x05, 3, id, ..., switch_id, current_floor, 1})
           (envoi réseau puis traitement local, voir §9)
  réception (locale ou distante) : 8C1139F0 sub6x05_handler
     si l'entité visée existe : son slot 24 8C113A78 TOKey_on_switch_flag_6x05
        -> switch_flag_set/clear_current_floor ; slots 19/20 (son, bascule switch_on)
     sinon : 8C03D2A8 switch_flag_set / 8C03D33C switch_flag_clear (étage de la commande)
  porte, chaque image :
     8C0827CC TObjDoor_update_door_state (TObjDoor : door_id)       ou
     8C0EF104 TODoorBase_update_lock_state (TODoor* : lock_switch_id, lock_mode)
        -> 8C03D3C4 switch_flag_is_set_current_floor(numéro)
```

Sources : `build/src/game/units/TOKey.c`, `build/src/game/units/TSwitch.c`,
`build/src/game/units/TObjDoor.c`, `build/src/game/units/TODoorBase.c` (preuves
`tests/mwshc/units/TOKey.cpp`, `tests/mwshc/units/TSwitch.cpp`, `tests/mwshc/units/TObjDoor.cpp`,
`tests/mwshc/units/TODoorBase.cpp`).

### 3.5 Événements de placement (vagues, portes qui s'ouvrent à la fin d'une vague)

```
TObjEvtCollision (type d'objet 0x0008) : 8C188578 TObjEvtCollision_run_task
   joueur local dans le rayon -> send_subcommand(6x67 {étage, event_id, local_slot})
                                 object_set_entry_or_flags(this, 8) ; this détruit
8C1887C8 sub6x67_handler
   étage courant : 8C187390 set_event_trigger(étage, id)
                     -> table d'actions 8C3254F0[type] :
                        0 set_event_action_none ; 1 8C1875A8 set_event_action_destroy
                           -> crée un TSetEvtDestroy (vtable 8C27D614)
   autre étage  : 8C187450 set_event_or_flags(étage, id, 4)   (rejoué plus tard par
                  8C1873EC set_events_replay_pending à l'init de la zone)
8C187AEC TSetEvtDestroy_run_task
   étape 0 : attend un délai puis map_enemy_sets_spawn_wave_into_list(salle, vague)
   étape 1 : attend que tous les ennemis de la liste soient morts
   étape 2 : 8C187C40 set_evt_script_run (script de fin de vague)
```

Opcodes du script de fin de vague (table `8C3255A0` de paires {décodeur, traitant}, lue dans
l'image ; **analyse certaine** pour la table, rôle **probable**) :

| op | décodeur | traitant | effet |
|---:|---|---|---|
| 0x0 | 8C187CAC `set_evt_script_call_op_0` | 8C187DC4 `set_evt_script_op_nop` | rien |
| 0x1 | 8C187CAC `set_evt_script_call_op_0` | 8C187DC8 `set_evt_script_op_end` | fin du script |
| 0x2..0x7 | — | — | entrées nulles : un octet 2..7 ferait sauter à l'adresse 0 |
| 0x8 | 8C187D0C `set_evt_script_call_op_2h` | 8C187DD4 `set_evt_script_op_spawn_objects` | objets d'une salle et d'un groupe |
| 0x9 | 8C187D0C `set_evt_script_call_op_2h` | 8C187DE0 `set_evt_script_op_spawn_wave` | ennemis d'une salle et d'une vague |
| 0xA | 8C187CC0 `set_evt_script_call_op_1h` | 8C187DEC `evt_send_switch_set_6x05` | pose un drapeau d'interrupteur (6x05) |
| 0xB | 8C187CC0 `set_evt_script_call_op_1h` | 8C187E4C `evt_send_switch_clear_6x05` | efface un drapeau (6x05) |
| 0xC | 8C187D7C `set_evt_script_call_op_1w` | 8C187E98 `send_trigger_set_event_6x67` | déclenche un autre événement (6x67) |
| 0xD | 8C187D0C `set_evt_script_call_op_2h` | 8C187EEC `set_evt_op_stop` | vague puis arrêt de la boucle |

Le dispatch est `(*table[op * 2])(op)` (octet lu passé en r4 : `mov r0,r4` en 8C187C5A) en 8C187C40 `set_evt_script_run` ; le décodeur relit
`table[op * 2 + 1]` (**prouvé**, `tests/mwshc/units/TSetEvtDestroy.cpp`). Aucun contrôle de borne sur
l'octet lu.

---

## 4. Fichiers d'une carte

8C03096C `scene_load_area_files` (appelée par la table 8C31D7B0, donc à chaque init de zone ;
**prouvé**, `tests/mwshc/units/vt8C26C9D0.cpp`) :

1. remet à zéro les tampons de la scène ;
2. choisit le nom de base : `map_variations_get_pairs(zone)[variante].variation`, avec la variante
   `map_variations[current_floor][0]` (ou `quest_floor_maps[current_floor][1]` en quête) ;
3. `gdFsChangeDir("SCENE")` puis :

| Fonction | Suffixe | Tampon / globale | Rôle |
|---|---|---|---|
| 8C030ACC `scene_load_collision_rel` | `c.rel` | 8C428260 `scene_collision_rel` | collision ; passée à `map_csn_ctrl` (§8.1) ; plafond 0x8000 en zone 0xF |
| 8C030B94 `scene_load_n_rel` | `n.rel` | 8C45C90C `scene_area_n_rel` | géométrie ; sa liste de textures reçoit le `.pvm` de la variante ; plafond 0xA000 en zone 0xF |
| 8C030CC8 `scene_load_t_rel` | `t.rel` | 8C45C910 `scene_t_rel` | lu par `TScene_ctor` et `TEF_PvrWave_create` |
| 8C030D3C `scene_load_tam_file` | `.tam` | — | animations de textures (rôle `speculative`) |
| 8C030C28 `scene_load_d_rel` | `d.rel` | tampon de `area_direct_compile_buffer_sizes[zone]` | compilé par 8C030E2C `scene_compile_direct_objects` puis libéré |

Puis `scene_patch_online_mine_map_header` (nom `speculative`). Libération : 8C030FF0
`scene_release_area_buffers`. Rechargement à chaud : 8C0310A4 `scene_reload_area_files`.

Placements (chargés hors de l'init de zone, §5) :

| Fichier | Lecteur | Entrées |
|---|---|---|
| `<base>o.dat` (`o_d.dat`, `o_c1.dat` selon le mode) | 8C186734 `load_object_set_file`, 8C186E1C `map_object_sets_load_o_dat` | `MapObjectSetEntry` de 0x44 octets |
| `<base>e.dat` (`e_d.dat`, `e_c1.dat`) | 8C1868E8 `load_enemy_set_file`, 8C186EBC `map_enemy_sets_load_e_dat` | `MapEnemySetEntry` de 0x48 octets |
| `<base>.evt` | 8C1870E0 `set_events_load_area_file` | en-tête : nombre en +8 ; entrées de 0x14 octets dès +0x10 |
| `<base>d.dat` (`ad.dat` en Ultimate) | 8C09D8D8 `map_d_dat_sets_load` | entrées de 0x44 octets (même format que `o.dat`) |

En quête, les placements viennent du `.dat` de la quête : 8C1501D4 `quest_dat_load_floor_sets`
(blocs de type 1 objets, 2 ennemis, 3 événements). Détail dans [36-quetes.md](36-quetes.md).

---

## 5. Placements (sets)

### 5.1 Chargement de toutes les zones

```
8C1864D0 map_sets_load_all_areas            (table 8C31BD50 en ligne ; 8C0E8318 hors ligne)
  set_file_buffer_alloc(0x8000)
  8C186614 map_load_all_object_set_files    zones 0..15 : load_object_set_file(zone, map_variations[zone])
                                             map_object_sets_assign_ids : entity_id = 0x4000 + n
  8C1866A4 map_load_all_enemy_set_files     zones 0..15 : load_enemy_set_file(...)
                                             map_enemy_sets_assign_ids  : entity_id = 0x1000 + n
8C1870A8 set_events_load_all_areas          (via 8C18704C set_events_init)
```

Les zones 0x10 et 0x11 (VERSUS) ne sont pas lues par ces boucles (**prouvé**, bornes de boucle dans
`build/src/game/units/str_SET_8C1864D0.c`). Le lobby passe par 8C186C38
`map_sets_load_single_area` (`map_visuallobby`).

Les variantes viennent :
- hors ligne de 8C1A9FC0 `map_variations_randomize` (rand() borné par les tables `8C294238`
  `map_variations_range_table_a` ou `8C2942C8` `map_variations_range_table_b` selon la séquence) ;
- en ligne de la commande 64 (`memcpy_wrap` vers `map_variations`, 0x80 octets = 16 zones) ;
- en quête de `qop_C4_map_designate` via 8C1503D4 `quest_map_designate`.

### 5.2 Tables globales des placements

| Globale | Type | Rôle |
|---|---|---|
| 8C47F750 `map_object_sets` | `MapObjectSetEntry *` | tableau de 0xBA0 entrées (toutes zones bout à bout) |
| 8C47F754 `map_enemy_sets` | `MapEnemySetEntry *` | tableau de 0x5A8 entrées |
| 8C47F758 `map_object_set_counts` | `u32[18]` | nombre d'entrées par étage |
| 8C47F7A0 `map_enemy_set_counts` | `u32[18]` | idem pour les ennemis |
| 8C47F80C `map_object_states` | `u32 *` | état persistant par objet (indice +0x30 de l'objet) |
| 8C47F810 `map_enemy_states` | `MapEnemyState *` | état par ennemi, 0xC octets (synchronisé par 6x6B) |
| 8C47F74C `map_sets_flags` | `u16` | bit 1 : créer les sets ; bits 8, 0x10 : d.dat converti, résolu |
| 8C47F840 `map_d_dat_sets` | `void *` | entrées du d.dat de l'étage |
| 8C47F844 `map_d_dat_set_count` | `s32` | leur nombre |
| 8C4F23C0 `map_variations` | `u32[18][2]` | variantes par étage |
| 8C4F2450 `quest_floor_maps` | `u32[18][3]` | {zone, variante 1, variante 2} par étage en quête |
| 8C42D684 `next_object_entity_id` | `s16` | prochain id d'objet (0x4000…) |
| 8C42D682 `next_enemy_entity_id` | `s16` | prochain id d'ennemi (0x1000…) |

Capacités (0xBA0, 0x5A8) : notes de 8C09D460 `map_sets_alloc` et 8C09D620 `map_sets_clear` dans
`symbols/function-names.csv` (**probable**). Le décalage d'un étage est la somme des compteurs des
étages précédents (`floor_create_object_sets`, **prouvé**).

### 5.3 Format d'une entrée de placement

`MapObjectSetEntry` (0x44 octets ; `build/src/include/types.h`, noms tirés de newserv, déjà
versionnés) et lecture faite par le code :

| Off. | Champ | Lu par (code prouvé) |
|---:|---|---|
| +0x00 | `base_type` (u16) | clé de recherche dans la table de création ; 0xFFFF = libre |
| +0x02 | `set_flags` (u16) | 1 = à créer, 2 = créé, 8 = échec ou consommé, 0x10 = visible |
| +0x04 | `index` (u16) | → objet +0x30 (indice d'état) |
| +0x08 | `entity_id` (u16) | → objet +0x20 (`TObjBase_init_from_set_entry`) |
| +0x0A | `group` | `floor_create_object_sets` crée d'office le groupe 0 |
| +0x0C | `room` | → objet +0x2C |
| +0x10 | position x, y, z (f32) | → +0x3C..+0x44 et +0x54..+0x5C |
| +0x1C | angles x, y, z (u32) | → +0x60..+0x68 |
| +0x28 | param1..3 (f32) | → +0x6C..+0x74 (`scale_x/y/z`) |
| +0x34 | param4..6 (u32) | → +0x88 `event_id`, +0x8C `object_param5`, +0x90 `plate_num` |
| +0x40 | pointeur vers l'objet créé | écrit par `floor_create_object_sets` |

La fabrique reçoit **l'adresse de l'entrée + 4** ; 8C01D694 `TObjBase_init_from_set_entry`
(slot 6 de `TObjBase`) lit donc `rec + 0xC` pour la position (**prouvé**,
`tests/mwshc/units/TObjMotion.cpp`). L'objet garde l'entrée en +0x84 (`set_entry`).

`MapEnemySetEntry` (0x48 octets) : +0x06 `num_children`, +0x0C `room`, +0x0E `wave_number`,
pointeur de l'ennemi en +0x44. `floor_create_enemy_sets` ne crée que la vague 0 ou les entrées au
drapeau 1, puis appelle le slot de vtable +0x160 avec `map_enemy_states[index]`.

### 5.4 Tables de création

`CreationEntry {u32 type; create; f32 distance; u32 flags}` (0x10 octets), fin à `type == 0xFFFF`
(`build/src/include/types.h`, `docs/21-data-tables.md`). `distance` est un **carré** : 250000 =
500² dans la plupart des entrées ; `camera_eye_within_dist_sq` la compare à la distance au carré
(**analyse certaine**, valeurs lues dans l'image). `flags` sert à réserver des places d'enfants
(8C09EC84 `create_table_get_flags`).

Extraits lus dans l'image :

- 8C2F47F0 `object_create_table_forest1` : 0x0000 `TObjPlayerSet_create` (point d'apparition),
  0x0001 `TObjParticle_create`, 0x0002 `TObjAreaWarpForest_create`, 0x0003
  `TObjMapWarpForest_create`, 0x0007 `TObjFogCollision_create`, 0x0008 `TObjEvtCollision_create`,
  0x0009 `TObjCollision_create`, 0x000E `TObjRoomId_create`, 0x0014 `TObjMapCsn_create`, 0x0080
  `TObjDoor_create`, 0x0081 `TObjDoorKey_create`, 0x0088 `TObjContainerBase2_create`, 0x0005
  `TItem_create`… (60 entrées).
- 8C2F4530 `object_create_table_city` : en plus 0x0043 `TObjCityMainWarp_create`, 0x0044
  `TObjCityAreaWarp_create`, 0x0046..0x0049 portes de la ville, 0x0040 `TShopGenerator_create`.
- 8C2F9A18 `enemy_create_table_city` : 35 fabriques de PNJ `TObjNpc*_create` (§10).

Une même table sert à deux zones : objets de BOSS01 et BOSS02 (8C2F6F90
`object_create_table_boss1`), ennemis de MACHINE1 et MACHINE2 (`docs/21-data-tables.md`).

---

## 6. Objets de carte

### 6.1 Hiérarchie utile

D'après `symbols/class-hierarchy.csv` (vtable, constructeur) :

```
TObject (0x20 octets)
└─ TObjBase        vtable 8C26C7FC  ctor 8C01D1EC `TObjBase_ctor`
   ├─ TObjPlayerSet, TObjRoomId, TObjEnvSound, TObjFogCollision, TOSwitchTimer, TOChatSensor...
   └─ TObjColli    vtable 8C26D6EC  ctor 8C052214 `TObjColli_ctor`   (0xE4 octets)
      ├─ TObjCollision (8C26C3F0), TObjEvtCollision (8C27D658), TObjMapCsn (8C27E3A8)
      ├─ TObjDoor (8C26FA94), TObjLazerFence*, TObjCityDoor (8C28103C)
      ├─ TObjWarpBase (8C2706E0)
      │   ├─ TObjMapWarp (8C27068C) : TObjMapWarpForest, TObjCityMapWarp...
      │   └─ TObjAreaWarp (8C2705E0) : TObjAreaWarpForest, ...Quest, ...Ending,
      │        TObjGoalWarpAncient, TObjWarpLobby, TObjCityMainWarp, TObjCityAreaWarp,
      │        TObjWarpBoss (8C283484), TObjWarpBoss03, TObjCityMainWarpChallenge
      ├─ TODecorBase (8C2735A0)
      │   ├─ TODoorBase (8C2735E8) : TODoorAncient01..09, TODoorCave01..03,
      │   │    TODoorMachine01..02, TOBarrierEnergy01, TODoorVS2Door01
      │   ├─ TOKey (8C27516C) : TObjDoorKey, TLazerFenceSw, TOKeyAncient01..03, TOKeyCave01,
      │   │    TOKeyMachine01, TOKeyGenericSw, TOKeyCol, TOSwitchItem,
      │   │    TOSensor (8C27A3F0) : TOSensorAncient01, TOSensorGeneral01
      │   ├─ TObjHashiBase, TOHealGeneral
      └─ TObjMotion < TObjAction
          ├─ TObjContainerBase (8C270240) et ses filles, TOContainerAncient*
          ├─ TOTrap (8C279164) : TOTrapAncient01, TOTrapAncient02(R)
          ├─ TOSymbolchatColli, TOAttackableCol
          └─ TObjEnemy → TObjNpcBase (8C276698), TObjNpcTown (8C26CF10)
```

Le nom de classe de référence est celui de `symbols/class-hierarchy.csv`. Depuis la phase 139,
`symbols/vtables.csv` le suit (`symbols/vtable-class-fixes.csv` : 8C26D6EC y est `TObjColli`).

### 6.2 Slots de vtable communs

Le slot N est à `vtable + 8 + 4 × N` (deux mots nuls en tête ; `docs/03-classes-rtti.md`). Noms de
`symbols/slot-names.csv` (**probable**) et implémentations de base lues dans l'image :

| Vtable de base | Slot (offset) | Nom | Base |
|---|---|---|---|
| `TObject` | 0 (+0x08) | dtor | 8C01D2B0 `TObjBase_dtor` pour `TObjBase` |
| `TObject` | 1 (+0x0C) | run_task | 8C0111C4 `TObject_run_task` |
| `TObject` | 2 (+0x10) | render | 8C0111C8 `TObject_render` |
| `TObject` | 3 (+0x14) | render_shadows | 8C0111CC `TObject_render_shadows` |
| 8C26C7FC (TObjBase) | 5 (+0x1C) | set_state | 8C0104FC `TObjBase_set_state` |
| 8C26C7FC (TObjBase) | 6 (+0x20) | init_from_set_entry | 8C01D694 `TObjBase_init_from_set_entry` |
| 8C26C7FC (TObjBase) | 7 (+0x24) | reset | 8C01D32C `TObjBase_reset` |
| 8C26C7FC (TObjBase) | 9 (+0x2C) | editor_apply_params | 8C010504 `TObjBase_editor_apply_params` |
| 8C26C7FC (TObjBase) | 10 (+0x30) | get_effect_pos | 8C010508 `TObjBase_get_effect_pos` |
| 8C26C7FC (TObjBase) | 11 (+0x34) | is_in_view | 8C01D3B0 `TObjBase_is_in_view` |
| 8C26D6EC (TObjColli) | 14 (+0x40) | on_player_action | 8C0104F0 `TObjColli_on_player_action` |
| 8C2706E0 (TObjWarpBase) | 15..18 | close_prompt, open_prompt, can_open_prompt, is_confirmed | 8C088AA8 `TObjWarpBase_close_prompt`… |
| 8C2705E0 (TObjAreaWarp) | 19 (+0x54) | do_warp | 8C0895A4 `TObjAreaWarp_do_warp` |
| 8C2735E8 (TODoorBase) | 16..21 | update_lock_state, update_closed, update_opening, update_open, update_closing, init_lock_params | 8C0EF104 `TODoorBase_update_lock_state`… |
| 8C27516C (TOKey) | 16..24 | check_trigger, update_on, update_off, on_switch_on, on_switch_off, offer_lock_on_target, send_switch_state, update_switch, on_switch_flag_6x05 | 8C113808 `TOKey_check_trigger`… 8C113A78 `TOKey_on_switch_flag_6x05` |

Le slot 1 de `TObjBase` est appelé par l'arbre des tâches (docs/arch/10-moteur.md). Les
slots 6 et 9 reçoivent l'entrée de placement.

### 6.3 Construction type d'un objet de carte

8C082498 `TObjDoor_create` (fabrique, **prouvé** `tests/mwshc/object_creates.cpp`, nom `certain`) :

```
this = THeap_heap_alloc(obj_heap, 0x10C)
8C0824DC TObjDoor_ctor(this, tl_05, rec)
   TObjColli_ctor ; vtable = 8C26FA94 ; name ; size = 0x10C
   vtable[8](rec)            -> slot 6 init_from_set_entry
   champs propres (door_id = event_id & 0xFF ; plate_num...)
   entity_alloc_collision_spheres(this, 8C30AB4C, 1)
   entity_flags |= 0x40000000
   8C054290 entity_register(this)
```

Règle générale (vue sur les fabriques de `build/src/game/units/TObj*.c`) : allocation sur
`obj_heap`, parent = liste de tâches `tl_05` pour les objets de carte (`tl_06` pour les objets
ramassables), puis `entity_register` pour entrer dans la liste des entités et les tests de
collision (**probable** : vu sur les portes, PNJ et capteurs, non recensé partout).

### 6.4 Portes

| Classe | Fichier | Logique |
|---|---|---|
| `TObjDoor` (type 0x0080) | `build/src/game/units/TObjDoor.c` | 8C0827CC `TObjDoor_update_door_state` : état +0xE4 : 0 verrouillée (attend `switch_flag_is_set_current_floor(door_id)`), 1 scène de caméra (+0xF4 `unlock_cutscene`, 0x50 images), 2 fermée (joueur à moins de 70 → 4), 4 ouverture, 5 ouverte, 3 fermeture. La collision est coupée en 4 et remise en 0 et 2. |
| `TODoorBase` et filles | `build/src/game/units/TODoorBase.c` | 8C0EF104 `TODoorBase_update_lock_state` : `lock_mode` (+0x104) 1 ouverte, 2 suit le drapeau `lock_switch_id` (+0x100), 3 s'ouvre une fois le drapeau posé, autre fermée. Bit 1 de `state` (+0x108) = déverrouillée. |
| `TObjCityDoor_*` (0x0046..0x0049) | `build/src/game/units/TObjCityDoor.c` | portes de la ville (boutique, guilde, téléporteur, infirmerie). |

Le numéro de porte vient du paramètre 4 de l'entrée (`event_id`, +0x88). Le son d'ouverture :
8C0EF594 `door_play_open_se`.

### 6.5 Clés, interrupteurs et capteurs (`TOKey`)

Champs (`symbols/field-names.csv`, **probable**) :

| Off. | Champ | Rôle |
|---:|---|---|
| +0x100 | `switch_id` | numéro de drapeau (`event_id` s'il est < 0x100, sinon -1) |
| +0x104 | `activate_radius` | 20.0 par défaut |
| +0x108 | `switch_state` | 0 normal ; 2 = sans drapeau (inactif) |
| +0x10C | `switch_on` | copie du drapeau de l'étage courant |
| +0x110 | `press_delay` | 0x1C images |
| +0x114 | `press_countdown` | décompte après l'action du joueur |
| +0x118 | `press_pending` | action en attente |

Initialisation : 8C113340 `TOKey_init_switch_id`. 8C1134F8 `TOKey_on_switch_on` choisit un son par
zone (tableau `switch` sur `get_current_map_area`).

Interrupteurs sans joueur : `TOSwitchTimer` (8C266580 `TOSwitchTimer_run_task`, envoi 6x93 par
8C2667E0 `TOSwitchTimer_send_switch_flags_6x93`), `TOSwitchItem`, `TOSwitchAttack`, `TOSensor`
(8C15CCF8 `TOSensor_update_switch`).

### 6.6 Téléporteurs

| Classe | Rôle | Fonction clé |
|---|---|---|
| `TObjAreaWarp` et filles | change d'étage : `area_num` (+0xF0) | 8C0895A4 `TObjAreaWarp_do_warp` : `area_dispatch_set_floor(area_dispatch, area_num, map_variations[area_num][0])`, `request_floor_change`, `npc_players_send_warp`, `player_send_inter_level_warp` |
| `TObjAreaWarpQuest` | idem en quête | 8C08A01C `TObjAreaWarpQuest_do_warp` |
| `TObjCityAreaWarp` | quitte le jeu vers le lobby | 8C1BEC10 `TObjCityAreaWarp_do_warp` (`should_leave_game = 1`) |
| `TObjCityMainWarp` | téléporteur principal de la ville | 8C1BE73C `TObjCityMainWarp_is_confirmed` ; zone tirée de `8C2944D8` `city_main_warp_area_nums` |
| `TObjWarpBoss` | téléporteur de salle de boss (menu, groupe) | 8C1E82AC `TObjWarpBoss_dispatch_state`, 8C1E8B04 `TObjWarpBoss_state_party_warp` |
| `TObjMapWarp` | téléporteur à l'intérieur de l'étage | 8C088D54 `map_warp_check_player_interaction` |

Rayon de déclenchement : `TObjWarpBase.trigger_radius` (+0xE4, 10.0 par défaut). Invite :
`warp_prompt` (+0xE8). Masque des téléporteurs principaux débloqués : 8C4F3660
`main_warp_unlocked`, écrit par 8C1BE444 `mainwarp_unlock` (bit `zone - 1`) et effacé par
8C1BE438 `mainwarp_clear_all`.

### 6.7 Boîtes, pièges, autres

- Boîtes : `TObjContainerBase` (vtable 8C270240) ; 8C084334
  `TObjContainerBase_take_physical_damage` ; la casse appelle 8C163278 `box_request_item_drop`
  (détail des objets tirés : [33-objets.md](33-objets.md)).
- Pièges : `TOTrap` (vtable 8C279164) : 8C14105C `TOTrap_run_task`, 8C1412A4
  `TOTrap_detect_player`, 8C141554 `TOTrap_try_hit` (**prouvé** : `tests/mwshc/units/TOTrap.cpp` ; 8C141554 par `tests/mwshc/map_objects.cpp`).
- Salle : `TObjRoomId` (type 0x000E) : 8C1859F4 `TObjRoomId_run_task` écrit la salle des joueurs
  par 8C01D778 `set_entity_room_id` selon le côté d'un plan (normale tournée de l'angle).
- Point d'apparition : `TObjPlayerSet` (type 0x0000), 8C08A784 `TObjPlayerSet_create`.
- Brouillard et poison : `TObjFogCollision` (0x0007), `TObjFogCollisionSwitch` (0x0018),
  `TObjFogCollisionPoison` (0x0160, ruines).

---

## 7. Drapeaux d'interrupteur

`8C473540` `floor_switch_flags` : `u8[576]` = 18 étages × 0x20 octets = 256 drapeaux par étage
(**prouvé**, `tests/mwshc/units/TSwitch.cpp`). Le drapeau `id` est le bit `id + 1` de l'étage,
**poids fort d'abord** dans chaque octet : octet `(id + 1) / 8`, masque `1 << (7 - (id + 1) % 8)`.
Le drapeau 0xFF déborde donc sur le premier octet de l'étage suivant (`(0xFF + 1) / 8 = 0x20`) ;
hypothèse : jamais utilisé.

| Fonction | Rôle |
|---|---|
| 8C03D2A8 `switch_flag_set` | pose (id < 0x100, étage 0..0x11) |
| 8C03D33C `switch_flag_clear` | efface |
| 8C03D3F4 `switch_flag_get` | lit (‑1 si étage hors borne) |
| 8C03D3D8 `switch_flag_is_set` | `get != 0` (utilisé par `qop_F82E_if_switch_pressed`) |
| 8C03D294 `switch_flag_set_current_floor` | sur `current_floor` ; le numéro arrive dans r4 sans être déclaré |
| 8C03D3C4 `switch_flag_is_set_current_floor` | 65 appels d'objets |
| 8C03D22C `floor_set_flags_clear`, 8C03D244 `quest_set_flags_clear` | memset 0x240 |
| 8C03D47C `set_flags_export`, 8C03D49C `set_flags_import` | copie pour la synchro 6x6E |

---

## 8. Collisions

### 8.1 Collision avec la carte (« csn »)

```
c.rel de la zone -> 8C030ACC scene_load_collision_rel
   -> 8C1A1EF4 TObjMapCsn_set_entries_from_table(map_csn_ctrl, *c.rel)
        remplit la liste de pointeurs à map_csn_ctrl + 0x20 avec les entrées de 0x18 octets
        jusqu'au mot nul
requêtes :
   8C011214 csnVector(a, b, masque)       segment a->b contre la carte (ligne de vue, murs)
   8C011290 csnVecterUnder(p, masque)     sol sous p (orthographe d'origine)
   8C011308 csnVectorUnder(p, cache, masque)   idem avec cache du polygone
   8C0113BC csnLookAt(a, b)               visée, masque 0x40000000
   résultat : pointeur 8C428A80 ou NULL
8C052350 entity_find_floor : csnVectorUnder avec le masque 0x55 (joueur local) ou 0x15 (autres)
```

Format d'une cellule (`build/src/game/units/str_csnVector.c`, **probable**) : centre en +0x04..+0x0C,
rayon en +0x10, masque en +0x14. Les cellules retenues vont dans la liste `8C428680` (255 au plus).
8C1A1E20 `TMapCsnCtrl_create` alloue `map_csn_ctrl` (8C4ED0E0, 0x820 octets) à chaque changement
d'étage. Les objets 0x0014 `TObjMapCsn` ajoutent des boîtes de collision (8 triangles calculés par
8C1A19AC `TObjMapCsn_init` à partir de `scale_x/y/z`).

La caméra utilise la même collision : 8C0A296C `TCameraCtrl_pull_eye_from_wall` (`csnVector`,
masque 0x100).

### 8.2 Collisions entre entités (sphères)

Chaque `TObjColli` porte un tableau de sphères (+0xDC `collision_spheres`, +0xE0
`collision_sphere_count`, entrées de 0x2C octets) alloué par 8C0523F4
`entity_alloc_collision_spheres` depuis un gabarit. Les tests :

| Fonction | Rôle |
|---|---|
| 8C0524FC `entity_collide_with_players` | sphères contre les joueurs |
| 8C0525E8 `entity_collide_with_enemies` | contre les ennemis |
| 8C0526D8 `entity_collide_with_objects` | contre les objets |
| 8C0529A4 `entity_spheres_collide` | test de deux entités |
| 8C0530AC `collision_masks_compatible` | filtre par masques |
| 8C0532F0 `collision_resolve_shape_push` | repousse (1820 octets) |
| 8C151268 `entity_collision_flag2_is_set` | bit 2 du mot +0x18 de la première sphère |

Source : `build/src/game/units/unit_8C0524FC.c` (preuve `tests/mwshc/units/unit_8C0524FC.cpp`,
noms `speculative`). Les portes coupent et remettent leur collision par 8C0545C8
`entity_set_collision_flags` / 8C0545E8 `entity_clear_collision_flags`.

---

## 9. Synchronisation réseau (renvoi lot 2)

`send_subcommand` (8C036BEC) envoie la sous-commande **puis la traite localement** (même chemin que
la réception ; note de `symbols/function-names.csv`, **probable**). Pour la carte :

| Sous-commande | Émetteur | Traitant | Effet |
|---|---|---|---|
| 6x05 | 8C11392C `TOKey_send_switch_state`, ops 0xA/0xB des événements | 8C1139F0 `sub6x05_handler` | drapeau d'interrupteur |
| 6x67 | 8C188578 `TObjEvtCollision_run_task`, op 0xC | 8C1887C8 `sub6x67_handler` | événement de placement |
| 6x6E | 8C01ACFC `send_set_flags_6x6E` | 8C01B070 `sub6x6E_handler` | état des drapeaux et événements pour un joueur qui arrive |
| 6x93 | 8C2667E0 `TOSwitchTimer_send_switch_flags_6x93` | 8C266890 `sub6x93_handler` | drapeaux posés par minuterie |
| 6x91 | — | 8C2630E4 `sub6x91_handler` | drapeau (voir lot 2) |
| 6x94 | 8C021CC0 `player_send_inter_level_warp` | 8C08960C `sub6x94_handler` | changement d'étage du groupe |
| commande 64 | serveur | 8C02E098 `cmd_64_handler` | variantes de carte, graine, difficulté |

Détail des formats : [20-reseau.md](20-reseau.md).

---

## 10. PNJ de la ville

Les PNJ sont des « ennemis » de la zone 0 : 8C2F9A18 `enemy_create_table_city` contient 35
fabriques `TObjNpc*_create` (types 0x0001..0x0032 ; lus dans l'image). Ils descendent de
`TObjEnemy` (`TObjNpcBase`, vtable 8C276698, 98 slots).

| Fonction | Rôle |
|---|---|
| 8C11FBC0 `TObjNpcMaleBase_create` | exemple de fabrique (0xD4 octets de code par fabrique) |
| 8C1214DC `npc_setup_common` | init commune : table de mouvement, sphère, `entity_register` |
| 8C120550 `TObjNpcBase_ctor` | constructeur ; `talk_mode` (+0x3C8) vient de l'entrée |
| 8C12073C `TObjNpcBase_run_task` | tâche |
| 8C120DA0 `TObjNpcBase_update_talk` | slot 92 : conversation ; crée un `TQuestThread` sur l'étiquette `quest_label` (+0x3C4) |
| 8C03C868 `TObjNpcTown_run_task` | PNJ promeneur (`TObjNpcTown`) |

Le texte d'un PNJ est donc un **script de quête** : changer un dialogue = changer l'étiquette ou le
script, voir [36-quetes.md](36-quetes.md). Les PNJ joueurs des quêtes hors ligne (`TNpcPlayer`) ne
sont pas couverts ici.

---

## 11. Globales clés

| Adresse | Nom | Type | Rôle |
|---|---|---|---|
| 8C45C904 `current_floor` | `u32` | étage courant |
| 8C45C908 `current_map_variation` | `u32` | variante chargée |
| 8C527F44 `quest_floor_maps_active` | `u32` | la quête remappe les étages |
| 8C4F2450 `quest_floor_maps` | `u32[18][3]` | {zone, var1, var2} par étage |
| 8C4F23C0 `map_variations` | `u32[18][2]` | variantes par étage |
| 8C45C920 `use_ultimate_maps` | `u32` | cartes Ultimate hors difficulté 3 |
| 8C480EC0 `difficulty` | `u32` | 3 = Ultimate (cartes `_ultimate`) |
| 8C4809C0 `area_dispatch` | `s32[7]` | +0 étage précédent, +4 courant, +0xC suivant, +0x10 variante courante, +0x18 variante suivante |
| 8C42D640 `floor_change_request` | `u32` | 1 = changement demandé |
| 8C43B9F0 `floor_change_packet` | `u8[128]` | copie de la commande 64 |
| 8C473540 `floor_switch_flags` | `u8[576]` | drapeaux d'interrupteur |
| 8C4F3660 `main_warp_unlocked` | `u32` | téléporteurs principaux |
| 8C4ED0E0 `map_csn_ctrl` | `TMapCsnCtrl *` | collision de la carte |
| 8C428260 `scene_collision_rel` | `void *` | `c.rel` chargé |
| 8C4EC6A0 `set_event_files` | `void *[18]` | fichiers `.evt` par étage |
| 8C4EC6EC `set_event_heap` | `THeap *` | tas des `.evt` (0x8000) |
| 8C4EC700 `set_evt_script_program` | `u8 *` | script d'événement en cours |
| 8C42D820 `battle_mode` | `u32` | mode combat (change les suffixes de fichiers) |
| 8C4ED300 `is_in_quest` | `u32` | quête en cours |

Confiances : `probable` pour toutes, sauf `map_object_sets` / `map_enemy_sets` (`certain`)
(`symbols/globals.csv`).

## 12. Structures clés

| Structure | Taille | Champs utiles |
|---|---|---|
| `TObject` | 0x20 | +0x00 `name`, +0x04 `flags` (bit 1 = détruire), +0x18 `vtable`, +0x1E `size` |
| `TObjBase` | ≥ 0x88 | +0x20 id d'entité (union), +0x2C salle, +0x30 indice d'état, +0x34 `entity_flags`, +0x3C pos, +0x48 pos précédente, +0x54 pos d'apparition, +0x60 angles, +0x6C `scale_x/y/z`, +0x84 `set_entry` |
| `TObjColli` | 0xE4 | +0x88 `event_id`, +0x8C `object_param5`, +0x90 `plate_num`, +0xD4 `acting_player_id`, +0xD8 `interact_kind`, +0xDC sphères, +0xE0 nombre |
| `TOKey` | — | +0x100..+0x118 (§6.5) |
| `TODoorBase` | — | +0x100 `lock_switch_id`, +0x104 `lock_mode`, +0x108 `state` |
| `TObjDoor` | 0x10C | +0xE4 `door_state`, +0xF4 `unlock_cutscene`, +0xF8 frames, +0x104 `door_id` |
| `TObjWarpBase` | — | +0xE4 `trigger_radius`, +0xE8 `warp_prompt`, +0xEC `warp_activator` |
| `TObjAreaWarp` | — | +0xF0 `area_num` |
| `TSetManager` | 0x24 | +0x20 état (0 création, 1 objets proches) |
| `TMapCsnCtrl` | 0x820 | +0x20 liste de cellules terminée par 0 |
| `AreaEntry` | 0xC | name, init, release |
| `CreationEntry` | 0x10 | type, create, distance (carré), flags |
| `MapObjectSetEntry` / `MapEnemySetEntry` | 0x44 / 0x48 | §5.3 |

Sources : `build/src/include/types.h`, `symbols/field-names.csv`, `symbols/class-fields.csv`.

---

## 13. Points d'accroche

1. **Changer la zone d'un étage ou ses fonctions** : entrée `area_table[n]` (8C313A80 + 0xC × n ;
   +4 init, +8 release). Un pointeur de fonction par zone, appelé seulement par
   8C0E7984 `area_dispatch_init` et 8C0E792C `area_dispatch_release` (et
   8C0E79E4 `area_release_current` à la sortie du mode).
2. **Ajouter une ressource chargée dans toutes les zones** : une paire {charge, libère} dans
   8C31D7B0 (12 paires, taille passée en dur : 0x60). Pas de place libre : il faut remplacer une
   paire, ou détourner `area_load_shared_assets` (un seul site par init de zone).
3. **Ajouter une ressource à une zone** : listes `8C2F8CA8[zone]` / `8C2FA8F4[zone]` (paires
   terminées par 0). Pas de place libre dans l'image : pointer l'entrée de la zone vers une copie
   allongée.
4. **Remplacer la fabrique d'un type d'objet ou d'ennemi** : champ `create` de l'entrée
   `CreationEntry` de la table de la zone (`object_create_tables[zone]` +0x10 × i + 4). Attention :
   BOSS01/BOSS02 et MACHINE1/MACHINE2 partagent une table.
5. **Rendre un objet plus ou moins lointain** : champ `distance` (carré) de la même entrée ; lu
   par `set_manager_spawn_objects_near_camera` pour les objets du `d.dat`.
6. **Changer le comportement d'une famille d'objets** : slot de vtable (offset `8 + 4 × slot`).
   Ex. : slot 19 de `TObjAreaWarp` (+0x54) = `do_warp` dans les 7 vtables listées par
   `build/src/game/units/TObjAreaWarpEnding.c` ; slot 16 de `TODoorBase` (+0x48) =
   `update_lock_state` dans 13 vtables.
7. **Ouvrir une porte ou forcer un interrupteur** : appeler 8C03D2A8 `switch_flag_set(id, étage)`
   (r4 = id, r5 = étage) ; ou envoyer une 6x05 (comme 8C11392C `TOKey_send_switch_state`) pour que
   tout le groupe le voie.
8. **Ajouter un opcode au script de fin de vague** : entrées nulles 2..7 de `8C3255A0` (paire
   {décodeur, traitant}). Choisir un décodeur existant (`set_evt_script_call_op_0`, `_1h`, `_2h`,
   `_1w`) et y mettre un traitant neuf.
9. **Agir à chaque changement d'étage** : souches de 4 octets (`rts ; nop`) appelées à chaque
   chargement : 8C189EFC `TLoadCtrl_create_for_mode_hook_stub`, 8C189F00
   `TLoadCtrl_finish_for_mode_hook_stub` et leurs variantes 8C1C7770, 8C1C7774, 8C207CE0, 8C207CE4 ;
   aussi 8C09DB10 `TSetManager_post_update_stub` (chaque image). Voir Pièges pour la taille.
10. **Variantes de carte** : `map_variations` après 8C1A9FC0 `map_variations_randomize` (hors
    ligne) ou après la copie de la commande 64 (8C1AA1A4 `memcpy_wrap`) ; bornes hors ligne dans
    `8C294238` / `8C2942C8`.
11. **Fichiers Ultimate** : tables `map_variations_ultimate` ; le patch newserv `UltimateMapFix`
    écrit déjà en 8C32FED0, 8C32FEE0, 8C32FEE8, 8C32FEF0 (`docs/21-data-tables.md`). Ne pas
    entrer en conflit.

---

## 14. Pièges

- **Étage ≠ zone.** Les placements, drapeaux, `area_dispatch` et `map_variations` sont indexés par
  l'étage ; les tables de création, de ressources et de sons par la zone
  (`get_current_map_area`). En quête les deux diffèrent.
- **`entrée + 4`.** Les fabriques reçoivent l'adresse de l'entrée de placement + 4, pas l'entrée.
  Une fabrique neuve qui lit `rec + 0x10` pour la position se trompe de 4 octets.
- **Distance au carré.** `CreationEntry.distance` est comparé à une distance au carré.
- **Noms de classe trompeurs.** `symbols/classes.csv` (observation brute des dumps) peut nommer une
  vtable d'après une fille ; `symbols/vtables.csv` est corrigé depuis la phase 139
  (`symbols/vtable-class-fixes.csv`). 8C1A1EF4 `TObjMapCsn_set_entries_from_table` reçoit en fait `map_csn_ctrl`, un
  `TMapCsnCtrl`. Toujours vérifier la classe dans `symbols/class-hierarchy.csv`.
- **Slots et offsets.** `vtable[k]` dans le pseudo-C est le mot `k` depuis le début de la vtable :
  slot = k − 2. `(*vtable[8])(rec)` dans `TObjDoor_ctor` est le slot 6.
- **Arguments implicites.** 8C03D294 `switch_flag_set_current_floor` et 8C03D328
  `switch_flag_clear_current_floor` lisent r4 sans paramètre déclaré (le pseudo-C montre `in_r4`).
  Un appel patché doit mettre l'id dans r4.
- **Tables sans borne.** `set_evt_script_run` indexe `8C3255A0` par un octet sans contrôle ; les
  opcodes 2..7 ont un traitant nul (saut en 0). `floor_create_object_sets` n'accepte que
  `floor < 0x12` pour le décalage mais lit `map_object_set_counts[floor]` quel que soit `floor`.
- **Capacités fixes.** 0xBA0 entrées d'objets, 0x5A8 d'ennemis (toutes zones) ; tampon de lecture
  de placements 0x8000 ; tas d'événements 0x8000 ; liste de cellules de collision 255 ;
  `TMapCsnCtrl` 0x820 octets soit au plus 0x1FF cellules (déduit de la taille ; hypothèse).
- **Zone 0xF (lobby).** `c.rel` > 0x8000 ou `n.rel` > 0xA000 : le fichier est ignoré sans
  message (taille remise à 0).
- **Zones 0x10, 0x11.** Pas lues par `map_load_all_object_set_files` (boucle 0..15).
- **Souches de 4 octets.** Une souche `rts ; nop` n'a que 4 octets : on n'y loge qu'un `bra`
  (±4 Kio) avec son créneau de délai, ou un `mov.l`/`jmp` vers un code plus loin qui déborde sur la
  fonction suivante. Voir [40-patch-sh4.md](40-patch-sh4.md).
- **Pointeurs de méthode.** `TSetManager_run_task` passe par `__ptmf_scall` et une table copiée à
  la première exécution (`TSetManager_run_task_ptmfs`) : patcher la table source ne sert plus après
  la première image.
- **Traitement local des sous-commandes.** `send_subcommand` exécute la commande localement : un
  patch dans un traitant 6x s'applique aussi aux actions du joueur local.
- **Domaines patchés par newserv.** Mort et retour en ville (`return_to_city_after_death`), PNJ et
  quêtes : ne rien déduire des dumps RAM (`docs/84-newserv-patched-dumps.md`).

---

## 15. Modifier X → regarder Y

| Modifier | Regarder |
|---|---|
| la zone chargée pour un étage | `area_dispatch` (8C4809C0), 8C0E7A84 `area_dispatch_set_floor`, `quest_floor_maps`, 8C032B10 `get_current_map_area` |
| ce qui est chargé à l'entrée d'une zone | `area_table` (8C313A80), 8C122EC8 `area_load_shared_assets` (table 8C31D7B0), listes 8C2F8CA8 / 8C2FA8F4, 8C122F68 `area_create_common_objects` |
| la carte ou sa variante | 8C03096C `scene_load_area_files`, `map_variations`, 8C1A9FC0 `map_variations_randomize`, `map_file_names_normal` |
| le type d'objet créé par un placement | `object_create_tables` (8C2F7920) / `enemy_create_tables` (8C2FA308), 8C09E02C `floor_create_object_sets` |
| l'ouverture d'une porte | 8C03D2A8 `switch_flag_set`, 8C0827CC `TObjDoor_update_door_state`, 8C0EF104 `TODoorBase_update_lock_state`, 6x05 |
| une vague d'ennemis ou son script de fin | 8C187390 `set_event_trigger`, 8C187AEC `TSetEvtDestroy_run_task`, table 8C3255A0 |
| un téléporteur | slot 19 `do_warp` (8C0895A4 `TObjAreaWarp_do_warp`), 8C01C1D0 `request_floor_change`, 8C115660 `game_mode_online_change_floor` |
| la collision avec les murs ou le sol | 8C011214 `csnVector`, 8C011308 `csnVectorUnder`, 8C052350 `entity_find_floor`, `map_csn_ctrl` |
| le dialogue d'un PNJ de la ville | 8C120DA0 `TObjNpcBase_update_talk` (+0x3C4 `quest_label`), puis [36-quetes.md](36-quetes.md) |

---

## 16. Zones restées inconnues

- Format exact des fichiers `n.rel`, `t.rel`, `.tam`, `d.rel` et du polygone pointé par une cellule
  de collision (+0x00 de l'entrée de 0x18 octets). À lire : 8C030E2C
  `scene_compile_direct_objects`, 8C011960 `csn_vector_test_cell_polys`, 8C011B94
  `csn_under_test_cell_polys`. Cette dernière rend le **dernier** sol de la liste, pas le plus proche : la réponse est
  écrite même si le test de distance échoue (8C011D4E ; mesuré, doc 274 de pso-v2-ep2).
- Sens précis des masques de collision (0x15, 0x55, 0x100, 0x40000000) : seules les valeurs sont
  sûres.
- Rôle exact du `d.dat` (objets créés près de la caméra) par rapport à `o.dat` : le code est
  prouvé, l'usage de jeu est une hypothèse.
- Champs de l'entrée d'événement `.evt` au-delà de +0 (id), +4 (drapeaux), +6 (type), +8 (salle),
  +0xA (vague) : délai et position du script non vérifiés.
- Suffixes `o_d.dat` / `o_c1.dat` : condition exacte (mode en ligne, `battle_mode`, globale
  `8C527F40`) non relue.
- Les tables `8C2F8CA8`, `8C2FA8F4`, `8C31D7B0`, `8C31D810`, `8C31BD50`, `8C3255A0` n'ont pas de nom
  dans `symbols/` (adresses seules ; contenu lu dans l'image).
- `TObjNpcTown`, `TNpcPlayer` (PNJ joueurs), fenêtres de la carte (`TWindowSubAreaMap`) et radar
  (`TRaderMapCore`) : non détaillés.
- 8C042550 `find_floor_below_point` : dans un trou non prouvé ; rôle tiré de son nom seul.

---

## 17. Auto-contrôle

Méthode : toutes les paires « adresse `nom` » du document (hors cette section) sont extraites,
puis 20 sont tirées avec `random.Random(2026).sample`. Chaque élément est relu dans
`build/src/index.csv` (nom à l'adresse) et dans le pseudo-C ou l'image pour l'affirmation qui
l'accompagne.

229 paires distinctes ; tirage : 8C030E2C, 8C09E76C, 8C186734, 8C186EBC, 8C1BEC10, 8C4EC6A0,
8C030B94, 8C4F2450, 8C0532F0, 8C1924A0, 8C1AA1A4, 8C187DD4, 8C122D34, 8C42D684, 8C187E98, 8C187DC4,
8C47F810, 8C293AD6, 8C42D640, 8C32FEB8.

Résultat : **20/20 conformes** (nom à l'adresse dans `symbols/` et affirmation relue). Relectures
notables : 8C1BEC10 `TObjCityAreaWarp_do_warp` ne fait que `snd_play_se_at_pos(5)` puis
`should_leave_game = 1` ; 8C187DD4 `set_evt_script_op_spawn_objects` appelle
`map_object_sets_spawn_group` avec les arguments laissés dans les registres par le décodeur
`_2h` ; 8C1AA1A4 `memcpy_wrap` copie bien vers `map_variations` ; 8C0532F0 fait 1820 octets
(`build/src/index.csv`). `python3 tools/arch_check.py docs/arch/35-cartes.md` : 0 erreur.
