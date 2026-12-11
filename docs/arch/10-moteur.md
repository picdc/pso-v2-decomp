# 10 — Moteur : démarrage, boucle, tâches `TObject`, tas

_Phase 138, lot 1 (US1 de `specs/137-arch-1/spec.md`). Rédigé le 2026-12-11._

Ce document décrit le squelette du jeu : comment 1ST_READ démarre, comment la boucle principale
enchaîne les modes de jeu, comment une trame appelle l'arbre des tâches `TObject`, et comment la
mémoire est allouée. Les sous-systèmes sont dans des documents voisins :

- [11-fichiers](11-fichiers.md) : GD-ROM, ADXF, archives GSL et AFS, PRS, REL, lecteur asynchrone.
- [12-rendu](12-rendu.md) : Ninja, Kamui, caméra, textures, FPSCR.
- [13-peripheriques](13-peripheriques.md) : manettes, clavier, son, VMU.

Niveaux de certitude (règles communes de la phase) : **prouvé** (source recompilée à l'octet,
fichier `tests/mwshc/...`), **analyse certaine**, **probable**, **hypothèse**.

## 1. Rôle et schéma d'appel

Le jeu tourne dans **une seule boucle**, sans fil d'exécution propre. Chaque mode de jeu (logo,
titre, menus, hors ligne, en ligne, démos…) fournit trois fonctions : initialisation, trame,
libération. La fonction de trame fait tout le travail d'une image puis attend la synchronisation
verticale. Deux rappels d'interruption de Ninja (VSync et fin de rendu) exécutent en plus deux
petits arbres de tâches.

```text
8C010000 program_entry_start              (CCR : invalide le cache d'instructions)
└─ 8C34D788 _INIT                         (pile 8C00C000..8C00F400 remplie de "SEGA")
   ├─ 8C34D7C8 _INITSCT                   (.bss à zéro, copie de .data)
   ├─ 8C34D7B8 _INITLIBH                  (ovMdlEntryTbl(8C010000))
   ├─ 8C01BBEC main_sequence_loop         (ne revient jamais)
   │  ├─ 8C01BC98 game_system_init        (une fois)
   │  │  ├─ 8C03071C system_init          (syHwInit, syMallocInit, njInitSystem, pdInitPeripheral,
   │  │  │                                 gdFsInit, constructeurs statiques → main_task, obj_heap)
   │  │  ├─ tampons Ninja (syMalloc), pad_init, vmu_system_init, rappels VSync / fin de rendu
   │  │  └─ async_file_reader_init, snd_system_init, polices, tables AFS, effets…
   │  ├─ tant que game_mode.mode != 0 :
   │  │  ├─ game_mode_table[mode].init()
   │  │  ├─ tant que exit_request == 0 : game_mode_table[mode].run(); frame_counter++
   │  │  └─ game_mode_table[mode].release() ; mode = next_mode
   │  └─ 8C01C054 game_system_shutdown    (puis boucle vide)
   └─ 8C34D7C0 _FINISHLIBH                (jamais atteint)

Trame type (8C0E7C9C game_mode_offline_frame, mode 15) :
  pad_update_states → keyboard_update_state
  → TMainTask_run_task(main_task)   = run_task de chaque tâche (slot 1), parcours en profondeur
  → TMainTask_render(main_task)     = render de chaque tâche (slot 2)
  → debug_dump_task_tree → TMainTask_render_shadows (statistiques de debug seulement)
  → async_file_reader_update → snd_update_frame → vmu_file_task_update → vmu_lcd_update
  → screenshot_save_to_vmu → reset logiciel / lecteur ouvert / demandes d'étage et de quête
  → njWaitVSync

Interruptions (rappels Ninja posés par game_system_init) :
  VSync      : 8C01C268 vsync_callback  → sdSysServer (son) puis TObject_run_tasks(vsync_task_root)
  fin rendu  : 8C01C2A0 eor_callback_run_tasks → TObject_run_tasks(eor_task_root)
```

## 2. Démarrage

### 2.1 Point d'entrée et runtime

| Adresse et nom | Rôle | Preuve / niveau |
|---|---|---|
| 8C010000 `program_entry_start` | Première instruction de 1ST_READ. `CCR = (CCR & 0x89AF) | 0x800` (invalidation du cache d'instructions), puis `_INIT`. 32 octets. | `build/src/game/units/_gaps/8C010000-8C010000_program_entry_start.c` ; probable (`symbols/function-names.csv`) |
| 8C34D788 `_INIT` | Remplit 8C00C000..8C00F400 du mot `0x41474553` ("SEGA", marquage de pile), puis `_INITSCT`, `_INITLIBH`, `main_sequence_loop`, `_FINISHLIBH`. | `build/src/sdk/strt2.c` ; analyse certaine (correspondance exacte du SDK `strt2.obj`) |
| 8C34D7C8 `_INITSCT` | Met `.bss` à zéro, copie `.data` depuis la ROM, efface 8C5328A0..8C5DDC00. | `build/src/sdk/strt2.c` ; analyse certaine |
| 8C34D7B8 `_INITLIBH` | `ovMdlEntryTbl(0x8C010000)` (8C374E42 `ovMdlEntryTbl`). | `build/src/sdk/strt2.c` ; analyse certaine |
| 8C01BBEC `main_sequence_loop` | Boucle des modes (§3). Ne revient jamais : après `game_system_shutdown`, boucle vide. | **prouvé** : `tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` |
| 8C01BC98 `game_system_init` | Initialisation unique (§2.2). | **prouvé** : même fichier |
| 8C01C054 `game_system_shutdown` | Libérations dans l'ordre inverse ; `dp_program_launch` puis, en cas d'échec, `system_shutdown` et `syBtExit` (retour au BIOS). | **prouvé** : même fichier |
| 8C03071C `system_init` | `syHwInit`, `syMallocInit(0x8C5DDC20, 0xA223E0)`, `njInitSystem(mode, 0, 2)`, `syHwInit2`, `pdInitPeripheral`, `syRtcInit`, `gdFsInit` (8 essais ; arrêt si erreur -0x17 / -0x21), table de constructeurs 8C411040, puis `__call_static_initializers`. | **prouvé** : `tests/mwshc/units/vt8C26C9D0.cpp` ; lu dans `build/src/game/units/TScene.c` |
| 8C030864 `system_shutdown` | `gdFsFinish`, destructeurs de la table 8C411054, `__destroy_global_chain`, `syRtcFinish`, `pdExitPeripheral`, `njExitSystem`, `syMallocFinish`, `syHwFinish`. | **prouvé** : même fichier |
| 8C18E4D4 `__call_static_initializers` | Appelle les 41 initialiseurs de 8C28FB30 `__sinit_table` (zone `sinit_text` 8C28D390..8C28FB30). | `build/src/runtime/MSLRuntimeDC.c` ; certain |
| 8C28D4A4 `sinit_main_task` | Construit 8C45C9C8 `main_task` (`TMainTask_ctor`), puis les deux racines 8C45C9F4 `eor_task_root` et 8C45CA20 `vsync_task_root`, et les inscrit dans 8C4EC920 `__global_destructor_chain` par 8C18E880 `__register_global_object`. | **prouvé** : `tests/mwshc/sinit_TObject_8C0330E4.cpp` |

Conséquence importante : **`obj_heap` et l'arbre des tâches existent dès `system_init`**, avant
la suite de `game_system_init`. Les constructeurs statiques tournent après `syMallocInit`, car
`TMainTask_ctor` alloue ses tas par `syMalloc` (§5).

### 2.2 `game_system_init` dans l'ordre

Lu dans la preuve `tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` (**prouvé**) :

1. `njSetBorderColor(0)`, `njSetTextureMemorySize(0x100000)`, `mwMngPreInit_wrap`.
2. 8C37ED26 `syCblCheck` choisit le mode vidéo : câble 1 (VGA) → `system_init(0x31, 0, 2)` ;
   câble 2 → `system_init(0x2007A, 0, 2)`, aspect 1:0.9061 et 8C42D638 `display_test_active` = 1 ;
   sinon `system_init(0x38, 0, 2)`. Le mode est gardé dans 8C42D618 `sofdec_init_prm`.
3. `gdFsChangeDir("PSO")` : tous les fichiers sont lus dans le répertoire `PSO` du GD-ROM.
4. 8C033C18 `pvm_texname_buffer_alloc`, puis cinq tampons Ninja par `syMalloc` :
   8C42D614 `nj_matrix_stack` (0x2000), 8C480080 `game_system_buffer` (0x400),
   8C42D660 `nj_texture_buffer` (0x40000), 8C42D670 `nj_shape_buffer` (0x6000),
   8C42D664 `node_matrix_buffer` (0x1900).
5. `njInitTextureBuffer`, `njInitVertexBuffer(-4, 0, 0x2C000, 0, 0x7000)`, `njInitPrint`,
   `njInit3D`, `njInitShape`, `njInitMatrix(pile, 0x80, 0)`, `njInitTexture(8C4603E4, 0x400)`.
6. 8C01D988 `pad_init`, `syRtcInit`, 8C01C17C `set_initial_game_mode` (mode 1, ou 19 si
   `display_test_active`), 8C010080 `vmu_system_init`, `syTmrGenStart`, `pdKbdInit`.
7. GD : 8C10514C `gdfs_error_flag_clear`, `gdFsEntryErrFuncAll(gdfs_error_callback, 0)`.
8. Rappels : `njSetVSyncFunction(vsync_callback)`, `njSetEORFunction(eor_callback_run_tasks)`.
9. 8C041344 `async_file_reader_init`, 8C05F9CC `snd_system_init`.
10. Réglages Ninja : `njControl3D(8)`, fond noir, filtre de texture 1, `njClipZ(-50, -10000)`,
    `njSetCheapShadowMode(0x60)`, `njPrintSize(12)`.
11. 8C03570C `network_config_init`, 8C23D7C4 `flash_reg_load`, 8C17C53C `char_files_init`,
    8C184B4C `vmu_lcd_reset`, contrôles des fichiers (8C0E9E28 `check_opening_movie_files`,
    8C0E9E48 `check_bgm_files`), 8C23B680 `guild_card_file_load_at_boot` (attente active de la
    VMU), volumes de musique et d'effets lus dans le fichier de cartes (+0x3204 et +0x3206).
12. 8C1F912A `comkan_init`, 8C04B1F0 `font_init`, 8C1A67DC `display_test_run_if_enabled`,
    8C034A70 `load_platex_afs_tables`, 8C0A04B0 `effect_nt_load`, 8C04086C `particle_types_init`,
    8C0A98AC `particle_entries_load`, 8C11AC98 `load_shadow_texture`, 8C17BCA0 `dp_program_reset`.
13. `njUserClipping(0, {0, 0, 20, 15})` (rectangle 8C2EEE54 `game_system_clip_x0`).

## 3. Boucle principale et modes de jeu

### 3.1 État des séquences

8C42D600 `game_mode` est une structure de 0x14 octets (**prouvé**,
`tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` ; type dans `symbols/globals.csv`) :

| Offset | Champ | Écrit par |
|---|---|---|
| +0x00 | `mode` : mode courant (0 = fin du programme) | `main_sequence_loop`, `set_initial_game_mode`, boucles d'attente (mode 0 sur reset ou lecteur ouvert) |
| +0x04 | `next_mode` : mode suivant | 8C01C1A4 `change_sequence`, 8C01C1B4 `goto_return_sequence`, 8C01C234 `goto_next_sequence` |
| +0x08 | `return_sequence` | 8C01C244 `set_return_sequence` |
| +0x0C | `next_sequence` | 8C01C250 `set_next_sequence` |
| +0x10 | `exit_request` : 1 `change_sequence`, 2 retour, 3 suivante ; ≠ 0 termine la boucle de trame | les trois fonctions ci-dessus |

La boucle lit `mode`, appelle `init`, appelle `run` tant que `exit_request` vaut 0, appelle
`release`, puis copie `next_mode` dans `mode` si `exit_request` vaut 1, 2 ou 3. Un `run` nul
termine la boucle tout de suite. Chaque appel de `run` incrémente 8C428D44 `frame_counter`.

Demandes lues à chaque trame des modes de jeu (**prouvé**, même fichier) : 8C42D640
`floor_change_request` (8C01C1DC `floor_change_requested`), 8C42D644 `lobby_reload_request`
(8C01C200 `lobby_reload_requested`), 8C42D648 `quest_start_request` (8C01C228
`quest_start_requested`). Elles sont posées par le jeu (téléporteurs, quêtes, réseau : voir lot 3)
et traitées en fin de trame, hors de l'arbre des tâches.

### 3.2 Table des modes

8C2EECB0 `game_mode_table` : entrées `{init, run, release}` de 12 octets, indexées par
`game_mode.mode` (**analyse certaine** : mots lus dans l'image ; la preuve déclare 29 entrées, mais
l'image en contient 35, jusqu'à 8C2EEE48, et la boucle ne borne pas l'index).

| Mode | Entrée | init | run | release |
|---:|---|---|---|---|
| 0 | 8C2EECB0 | 0 | 0 | 0 (fin du programme) |
| 1 | 8C2EECBC | 8C1E69D0 `game_mode_logo_init` | 8C1E6B24 `game_mode_logo_run` | 8C1E6C30 `game_mode_logo_release` |
| 2 | 8C2EECC8 | 8C1CC088 `game_mode_02_init` | 8C1CC1F0 `frontend_mode_run` | 8C1CC470 `frontend_mode_release` |
| 3 | 8C2EECD4 | 8C013688 `game_mode_movie_init` | 8C1CC1F0 `frontend_mode_run` | 8C0136F0 `game_mode_movie_release` |
| 4, 7 | 8C2EECE0 | 8C0E9B0C `game_mode_empty_init` | 8C0E9B10 `game_mode_empty_run` | 8C0E9B14 `game_mode_empty_release` |
| 5 | 8C2EECEC | 8C0ED988 `game_mode_title_init` | 8C0ED9F4 `game_mode_title_run` | 8C0EDAA8 `game_mode_title_release` |
| 6 | 8C2EECF8 | 8C0E9C94 `game_mode_opening_movie_init` | 8C0E9D28 `game_mode_opening_movie_run` | 8C0E9DEC `game_mode_opening_movie_release` |
| 8 | 8C2EED10 | 8C1CC1C8 `game_mode_08_init` | `frontend_mode_run` | `frontend_mode_release` |
| 9 | 8C2EED1C | 8C0EDAD4 `game_mode_chara_making_init` | 8C0EDB20 `game_mode_chara_making_run` | 8C0EDBD4 `game_mode_chara_making_release` |
| 10..13 | 8C2EED28 | 8C1CC0D8 `game_mode_10_init`, 8C1CC100 `game_mode_11_init`, 8C1CC128 `game_mode_12_init`, 8C1CC150 `game_mode_13_init` | `frontend_mode_run` | `frontend_mode_release` |
| 14 | 8C2EED58 | 8C0EADD0 `game_mode_14_init` | 8C0EAE4C `game_mode_14_run` | 8C0EAF0C `game_mode_14_release` |
| 15 | 8C2EED64 | 8C0E7AB4 `game_mode_offline_init` | 8C0E7C70 `game_mode_offline_run` | 8C0E7F4C `game_mode_offline_release` |
| 16 | 8C2EED70 | 8C114FA4 `game_mode_online_init` | 8C115210 `game_mode_online_run` | 8C115588 `game_mode_online_release` |
| 17 | 8C2EED7C | 8C0EA170 `game_mode_ending_init` | 8C0EA2CC `game_mode_ending_run` | 8C0EA378 `game_mode_ending_release` |
| 18 | 8C2EED88 | 8C0C57F0 `game_mode_demo_movie_init` | 8C0C586C `game_mode_demo_frame` | 8C0C5918 `game_mode_demo_movie_release` |
| 19 | 8C2EED94 | 8C17BE60 `display_test_init` | 8C17BF14 `main_loop_run_frame` | 8C17C04C `display_test_release` |
| 20..25 | 8C2EEDA0 | démos 1 à 6 (8C0C595C `game_mode_demo1_init` …) | `game_mode_demo_frame` (partagé) | une par démo |
| 26 | 8C2EEDE8 | 8C0C5DC8 `game_mode_demo_sync_init` | 8C0C5E04 `game_mode_demo_sync_run` | 8C0C5E9C `game_mode_demo_sync_release` |
| 27 | 8C2EEDF4 | 8C1846A0 `game_mode_vmu_save_check_init` | 8C1848F8 `game_mode_vmu_save_check_run` | 8C184A00 `game_mode_vmu_save_check_release` |
| 28 | 8C2EEE00 | 8C1CC0B0 `game_mode_28_init` | `frontend_mode_run` | `frontend_mode_release` |
| 29 | 8C2EEE0C | 0 | 8C03F7D8 `game_mode_29_run` | 0 |
| 30 | 8C2EEE18 | 8C23B488 `game_mode_30_init` | 8C23B598 `game_mode_30_run` | 8C23B64C `game_mode_30_release` |
| 31 | 8C2EEE24 | 0 | 8C1E6F30 `game_mode_31_run` | 0 |
| 32 | 8C2EEE30 | 8C267E18 `game_mode_32_init` | 8C267FA8 `game_mode_32_run` | 8C267F60 `game_mode_32_release` |
| 33, 34 | 8C2EEE3C | 8C1CC1A0 `game_mode_33_init`, 8C1CC178 `game_mode_34_init` | `frontend_mode_run` | `frontend_mode_release` |

Les noms des modes 2, 8, 10..14, 28..34 sont des numéros : leur rôle exact (écran du frontal
choisi) est donné par la variable 8C334B78 `frontend_next_screen` (lot 3, menus). Le mode 16 envoie
`change_sequence(27)` sur reset logiciel (preuve `tests/mwshc/units/game_mode_online.cpp`).

### 3.3 Fonctions de trame

Il n'y a **pas** de fonction de trame unique. Au moins 20 fonctions répètent la même séquence
(`pad_update_states` … `njWaitVSync`) avec des variantes (liste des appelants de 8C03373C
`TMainTask_run_task`, comptée dans `build/decomp/`) :

| Fonction | Particularités | Preuve |
|---|---|---|
| 8C0E7C9C `game_mode_offline_frame` | traces `Condition E/O`, capture d'écran, demandes de quête puis d'étage | **prouvé** `tests/mwshc/units/str_TFileLoading.cpp` |
| 8C0E7DF4 `game_mode_offline_quest_frame` | variante en quête (ordre des demandes inversé) | **prouvé** même fichier |
| 8C11523C `game_mode_online_frame` | VMU retirée > 90 trames → déconnexion ; rechargement du salon ; sortie de partie | **prouvé** `tests/mwshc/units/game_mode_online.cpp` |
| 8C1153E0 `game_mode_online_quest_frame` | variante en quête | même unité |
| 8C1CC1F0 `frontend_mode_run` | demande d'écran 8C4F3940 `frontend_screen_request` (1 : détruit 8C4F3944 `frontend_screen`, 2 : crée l'écran suivant) ; test du lecteur GD | **prouvé** `tests/mwshc/units/unit_8C1CC0B0.cpp` |
| 8C17BF14 `main_loop_run_frame` | trame minimale (test d'affichage) | **prouvé** `tests/mwshc/units/unit_8C17BE60.cpp` |
| 8C17BF8C `display_test_loop` | boucle interne avec sortie sur 8C4EC4C0 `display_test_finished` | **prouvé** même fichier |
| 8C0C586C `game_mode_demo_frame` | appelle directement `TObject_run_tasks` et `TObject_render_nodes` sur des couches | `build/src/` ; probable |
| 8C105028 `loading_wait_frame` | trame d'attente des chargements bloquants : seulement `tl_su`, `tl_07`, `tl_particle` ; sortie au BIOS si le lecteur est ouvert | **prouvé** `tests/mwshc/units/gap_8C104FB4.cpp` |
| 8C115CB4 `main_loop_run_frame_with_disc_check` | trame des transitions en ligne | `build/src/` ; probable |

Des boucles d'attente du réseau (8C0105B4 `TSocket_resolve_domain`, 8C0107C0 `TTcpSocket_open`,
8C010A1C `TProtocol_wait_send_drain`) appellent aussi `TMainTask_render` et `njWaitVSync` : elles
font des trames « bloquantes » (voir lot 2).

### 3.4 Cadence

- Une trame se termine par 8C38D456 `njWaitVSync`. Le jeu n'appelle pas `njSetWaitVsyncCount`
  (8C38E16E `njSetWaitVsyncCount` : aucun mot de l'image ne contient son adresse) : la cadence est
  celle de Ninja par défaut (**probable** : 60 Hz en NTSC ; la valeur interne de Ninja n'est pas
  relue ici, **inconnu** si une trame lente saute une VSync).
- `TMainTask_run_task` mesure sa durée par `syTmrGetCount` / `syTmrCountToMicro` et l'écrit dans
  `main_task` +0x1C ; `TMainTask_render` écrit la sienne en +0x1E (**prouvé**,
  `tests/mwshc/tobject_size.cpp`).
- Les rappels VSync et fin de rendu tournent hors de la boucle (§4.6).

## 4. Tâches `TObject`

### 4.1 Structure `TObject` (0x20 octets)

**Prouvé** (`tests/mwshc/tobject.cpp`, `tests/mwshc/tobject_size.cpp` ; champs dans
`symbols/class-fields.csv` et `build/src/include/types.h`) :

| Offset | Champ | Rôle |
|---|---|---|
| +0x00 | `name` | `const char *` ; écrit par le constructeur de la classe la plus dérivée (le constructeur de `TObject` ne l'écrit pas sur DC) |
| +0x04 | `flags` (u16, non signé) | drapeaux de tâche (§4.3) |
| +0x06 | `id` (u16) | identifiant (usage selon la classe) |
| +0x08 | `prev` | frère précédent ; le **premier** enfant pointe sur le **dernier** (liste circulaire en arrière) |
| +0x0C | `next` | frère suivant ; 0 pour le dernier |
| +0x10 | `up` | parent |
| +0x14 | `down` | premier enfant |
| +0x18 | `vtable` | pointeur de vtable (§4.2) |
| +0x1C | `exec_time` (u16) | durée (µs) ; écrite pour `main_task` seulement |
| +0x1E | `size` (u16) | `sizeof(classe)`, écrit par chaque constructeur (713 constructeurs) ; `main_task` y met la durée du rendu |

Insertion (**prouvé**, `TObject_ctor` et `TObject_set_parent` dans `tests/mwshc/tobject.cpp`) :
un nouvel enfant est ajouté **en fin** de la liste des enfants du parent. L'ordre de parcours est
donc l'ordre de création.

### 4.2 Vtable et slots

Une vtable commence par deux mots nuls ; le slot *n* est à `vtable + 8 + 4n`
(`docs/03-classes-rtti.md`, `docs/42-slot-names.md`). Vtable de base 8C26CAA4 (classe `TObject`)
(**analyse certaine**, mots lus dans l'image) :

| Slot | Déplacement | Fonction de base | Rôle |
|---:|---|---|---|
| 0 | +0x08 | 8C03311C `TObject_dtor` | destructeur Metrowerks : r4 = this, r5 = drapeau (> 0 : libérer la mémoire par `obj_heap->heap_free`) |
| 1 | +0x0C | 8C0111C4 `TObject_run_task` (vide) | mise à jour par trame |
| 2 | +0x10 | 8C0111C8 `TObject_render` (vide) | rendu par trame |
| 3 | +0x14 | 8C0111CC `TObject_render_shadows` (vide) | ombres ; appelé seulement par quelques classes (§4.5) |
| 4 | +0x18 | 8C033470 `TObject_log` | saut terminal vers 8C011EFC `debug_print_stub` (vide) |

Les classes dérivées ajoutent leurs slots à partir de 5. Les rôles des slots nommés sont dans
`symbols/slot-names.csv` (348 lignes ; par exemple la famille d'objets de carte 8C26C7FC :
slot 5 `set_state`, slot 6 `init_from_set_entry`, slot 11 `is_in_view`). Les hiérarchies sont
dans `symbols/class-hierarchy.csv` et `docs/05-class-hierarchy.md`.

Vtable de 8C45C9C8 `main_task` : 8C26CA88 `TMainTask` (slots 0..3 redéfinis : 8C0336C8
`TMainTask_dtor`, 8C03373C `TMainTask_run_task`, 8C0337CC `TMainTask_render`, 8C03385C
`TMainTask_render_shadows`).

### 4.3 Drapeaux (`flags`, +0x04)

**Prouvé** (`tests/mwshc/tobject.cpp`, énumération reprise de pso-gc et vérifiée par le code) :

| Bit | Nom | Effet dans 8C0331E4 `TObject_run_tasks` / 8C0332A4 `TObject_render_nodes` |
|---|---|---|
| 0x01 | QUEUE_DESTRUCTION | à la prochaine visite : bit effacé, puis `delete` (slot 0, drapeau 1) si 0x20 est absent |
| 0x02 | CHILD_QUEUE_DESTRUCTION | détruit tous les enfants, appelle `run_task` une fois, efface le bit |
| 0x04 | (bit 2) | gèle la tâche : ni `run_task` ni enfants |
| 0x08 | (bit 3) | gèle la tâche ; posé par couche via 8C45CA48 `tl_flags` |
| 0x0F | DISALLOW_UPDATE | masque : un de ces bits suspend `run_task` et le parcours des enfants |
| 0x10 | DISALLOW_RENDER | `render` et les enfants ne sont pas rendus ; posé par couche via 8C45CA50 `tl_render_flags` |
| 0x20 | DISALLOW_DESTRUCTION | posé par le destructeur en entrée (évite la double destruction) ; empêche la destruction différée |

8C0A7F14 `TObject_queue_destruction_safe` pose 0x01 si l'objet n'est pas nul (61 destructeurs
l'appellent sur leur contrôleur de particules ; probable, `symbols/function-names.csv`).
8C03347C `TObject_all_parents_unqueued_for_destruction` remonte `up` et rend 0 si un ancêtre a 0x01
(**prouvé**). 8C033980 `TMainTask_tl_clear_flag_3` et 8C033A10 `TMainTask_tl_toggle_flag_3`
effacent ou basculent 0x08 sur les neuf couches (**prouvé**, `tests/mwshc/units/TObject_tasks.cpp`) :
c'est la pause globale.

### 4.4 Arbre global

| Adresse et nom | Contenu | Preuve |
|---|---|---|
| 8C45C9C8 `main_task` | objet statique `TMainTask` (0x20), racine de la trame | **prouvé** `tests/mwshc/tobject_size.cpp` |
| 8C45C980 `tl_su` | couche 0 ("TL_SU") : protocole et salon (`TGameProtocol`, `TLobby`, `TLoadCtrl`, `TQuestData`…) | ctor prouvé ; contenu : probable |
| 8C45C984 `tl_00` | fondus d'écran, films, fenêtres de premier plan (`TScreenFadeOut`, `TMovie`, `TWindowCtrl`) | probable |
| 8C45C988 `tl_01` | caméra (`TCameraCtrl`), fenêtres principales (`TWindowCtrlMain`), éditeurs | probable |
| 8C45C98C `tl_02` | scène et lumières (`TScene`, `TLight*`, `TFogCtrl`, `TSetManager`) | probable |
| 8C45C990 `tl_03` | joueurs (`TObjPlayer`) | probable |
| 8C45C994 `tl_04` | ennemis (`TObjEne*`, `TObjControl`) | probable |
| 8C45C998 `tl_05` | objets de carte (`TObjBase`, `TODoor*`, `TObjChip`, `TObjColli`) | probable |
| 8C45C99C `tl_06` | objets divers (objets au sol, PNJ, mag) | probable |
| 8C45C9A0 `tl_07` | effets (`TTec*Eff`, `TLightFlash`, `TWindowEff`) | probable |
| 8C45C9A4 `tl_particle` | particules et sprites (`TQuadSprite*`) | probable |
| 8C45C9F4 `eor_task_root` | racine hors `main_task` : tâches de fin de rendu (`TFogCtrl_EOR`, `TNECFontEORFunction`) | **prouvé** (racine) ; analyse certaine (enfants) |
| 8C45CA20 `vsync_task_root` | racine hors `main_task` exécutée à chaque VSync ; **aucun** constructeur du jeu n'y rattache d'enfant | **prouvé** (racine) ; analyse certaine (aucun enfant trouvé dans `build/src/`) |
| 8C4E65D0 `rel_holder_root` | racine des porteurs de fichiers REL (11-fichiers) ; jamais parcourue par trame | probable |

Le contenu des couches vient des appels `X_ctor(..., tl_NN)` relevés dans `build/src/game/`
(comptage brut, **probable** : un objet peut aussi être rattaché à un parent qui n'est pas une
couche). Les dix couches sont créées dans cet ordre par 8C033498 `TMainTask_ctor` : l'ordre
de `run_task` et de `render` est donc `tl_su`, `tl_00` … `tl_07`, `tl_particle`.

`tl_flags` (8C45CA48) et `tl_render_flags` (8C45CA50) : le bit *i* correspond au *i*-ième enfant de
`main_task` (bit 0 = `tl_su`). `TMainTask_run_task` recopie le bit dans 0x08 de chaque couche
quand la valeur change (comparée à 8C45CA4C `tl_flags_prev`) ; `TMainTask_render` fait de même
avec 0x10 (8C45CA54 `tl_render_flags_prev`). **Prouvé** (`tests/mwshc/tobject_size.cpp`).
Aucun écrivain de ces deux mots n'est visible dans l'export (`symbols/globals.csv`) : ils restent à
0 en jeu normal.

### 4.5 Parcours par trame

8C0331E4 `TObject_run_tasks` (**prouvé**, `tests/mwshc/tobject.cpp`) :

```text
c = this->down
tant que this->down != 0 et c != 0 :
    node = c ; c = c->next              ← le suivant est lu AVANT d'agir sur node
    si node->flags & 0x0F :
        si 0x01 : effacer 0x01 ; si pas 0x20 : delete node (slot 0)
        sinon si 0x02 : détruire ses enfants, node->run_task(), effacer 0x02
        (0x04 ou 0x08 : rien de plus)
    sinon :
        node->run_task()                 ← slot 1, appel virtuel
        node->run_tasks()                ← récursion sur les enfants
```

8C0332A4 `TObject_render_nodes` (**prouvé**) : pour chaque enfant sans 0x10, `render()` (slot 2)
puis récursion. 8C0332D8 `TObject_render_shadows_for_each_node` appelle le slot 3 sur tout le
sous-arbre, sans test de drapeau ; seuls 8C1AA6CC `TObjBgmColCtrl_render_shadows` et 8C19E42C
`TQuestColCtrl_render_shadows` l'appellent (comptage `build/decomp/`).

8C03385C `TMainTask_render_shadows` **ne rend pas d'ombre** sur DC : il appelle 8C011F00
`debug_draw_heap_stats` (affiche la taille libre du tas et les durées si 8C428AF8
`debug_show_heap` ≠ 0) et 8C011EEC `FUN_8c011eec` (vide). 8C033330 `debug_dump_task_tree`
parcourt l'arbre entier à chaque trame mais n'imprime rien (8C011EF4 `debug_printf_stub_8C011EF4`
est vide). **Prouvé** (`tests/mwshc/units/TObject_tasks.cpp`, `tests/mwshc/families_p12.cpp`).

Des classes parcourent elles-mêmes un sous-arbre : 8C1BF2CC `TWindowCtrlMain_run_task`,
8C066910 `TBoss1Dragon_run_task`, 8C144680 `TBoss2DeRolLe_run_task`, 8C2280FC
`TAdDrawLineCtrl_run_task` appellent `TObject_run_tasks` sur leurs enfants (comptage
`build/decomp/`, analyse certaine).

### 4.6 Rappels d'interruption

| Adresse et nom | Rappel | Fait |
|---|---|---|
| 8C01C268 `vsync_callback` | `njSetVSyncFunction` | si 8C4792F8 `sound_ports_open` : 8C1009F8 `snd_bgm_update_variant_switch` et 8C3530B4 `sdSysServer` ; puis `TObject_run_tasks(vsync_task_root)` |
| 8C01C2A0 `eor_callback_run_tasks` | `njSetEORFunction` | saut terminal vers `TObject_run_tasks(eor_task_root)` (8 octets) |

**Prouvé** (`tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp`, `tests/mwshc/tail_calls.cpp`).
Que ces rappels tournent dans le contexte d'interruption de Ninja est **probable** (API Ninja
`njSetVSyncFunction` / `njSetEORFunction`) ; le code d'appel du SDK n'a pas été relu.

### 4.7 Création et destruction

Forme d'une création (**analyse certaine**, par exemple 8C0A2FD8 `TCameraCtrl_create` dans
`build/src/game/units/TCameraCtrl.c`, et `new` des preuves) :

```text
p = THeap_heap_alloc(obj_heap, sizeof(Classe))   ; operator new de TObject
si p != 0 : Classe_ctor(p, parent)               ; le ctor chaîne jusqu'à TObject_ctor(p, parent)
```

- 8C0330E4 `TObject_ctor` (**prouvé**) : `flags = 0`, `up = parent`, `down = 0`, ajout en fin
  de la liste des enfants. Le parent peut être nul (objet hors arbre : écrans du frontal créés sans
  parent, racines statiques).
- Chaque constructeur dérivé installe sa vtable en +0x18 **après** le constructeur parent, puis
  écrit `name` et `size` (`docs/05-class-hierarchy.md`).
- 8C03311C `TObject_dtor` (**prouvé**) : si 0x20 est absent, pose 0x20, détruit tous les enfants
  (slot 0 de chacun), se retire de la liste du parent ; puis libère la mémoire par 8C122B3C
  `THeap_heap_free` si r5 > 0. 406 fonctions l'appellent (comptage `build/decomp/`).
- Destruction différée : poser 0x01 dans `flags`. La destruction a lieu à la prochaine visite du
  parent dans `TObject_run_tasks` (avant le `run_task` de cette trame-là).
- 8C0331C0 `TObject_delete_children` (**prouvé**) : `delete` du premier enfant tant qu'il existe.
- 8C033878 `TMainTask_tl_delete_children` (**prouvé**) : vide les neuf couches `tl_00`..`tl_particle`
  (pas `tl_su`) ; appelé par les libérations de modes (8C17C04C `display_test_release`, frontal).
- 8C0333FC `TObject_set_parent` (**prouvé**) : retire puis rattache en fin de liste.

### 4.8 Tables de modules par mode

Les `init` / `release` des modes appellent 8C013620 `call_init_table` et 8C01364C
`call_release_table` (**prouvé**, `tests/mwshc/units/gap_8C013620.cpp`) sur des tables de paires
`{init, release}` de 8 octets. L'init parcourt la table dans l'ordre ; la libération à l'envers.
Une entrée nulle est sautée.

| Table | Taille (octets) | Utilisée par | Niveau |
|---|---:|---|---|
| 8C313BE8 | 0x118 (35 paires) | 8C0E7AB4 `game_mode_offline_init` / 8C0E7F4C `game_mode_offline_release` | analyse certaine (`build/src/game/units/game_mode_offline_init.c`) |
| 8C31BC48 | 0x108 (33 paires) | 8C114FA4 `game_mode_online_init` / 8C115588 `game_mode_online_release` | analyse certaine (`build/src/game/units/str_map_visuallobby.c`) |
| 8C334B84 `frontend_mode_table` | 0x118 | 8C1CC33C `frontend_mode_common_init` | **prouvé** (`tests/mwshc/units/unit_8C1CC0B0.cpp`) |
| 8C325248 | 0x28 | 8C17BE60 `display_test_init` | **prouvé** (`tests/mwshc/units/unit_8C17BE60.cpp`) |
| 8C314324, 8C314208, 8C31BD50, 8C31D7B0, 8C31D810, 8C345980 | 0x20 à 0x60 | modes 14, fin, zones, techniques, mode 30 | analyse certaine (appels relevés dans `build/src/game/`) |

Extrait de 8C313BE8 (hors ligne), mots lus dans l'image : 8C242D34 `challenge_mode_area_init`
(libération nulle en 8C313BEC), 8C04C5CC `text_system_init` / 8C04C630
`language_resources_release`, 8C1BF100 `window_roots_init_default`, 8C179728 `battle_param_init`,
8C0522D8 `entity_system_reset`, 8C1216FC `fog_system_init`, 8C01E648 `load_player_motion_data`,
8C073550 `item_scene_init`, 8C09D460 `map_sets_alloc`, 8C20AD64 `word_select_data_load`,
8C24EE24 `player_battle_system_init` / 8C24EF34 `player_battle_system_release` (dernière paire).

## 5. Tas et allocateurs

### 5.1 Zones

| Zone | Adresse | Taille | Créée par | Niveau |
|---|---|---|---|---|
| Tas Shinobi `syMalloc` | 0x8C5DDC20 → 0x8D000000 | 0xA223E0 | `syMallocInit` dans 8C03071C `system_init` | analyse certaine (`build/src/game/units/TScene.c`) ; zone `data_bss` de `symbols/memory-map.csv` juste avant |
| `obj_heap` (8C4EA2E0) | dans le tas Shinobi | 0x60000 | 8C033498 `TMainTask_ctor` (`new THeap(0x60000, 16)`) | **prouvé** `tests/mwshc/tobject_size.cpp` |
| `alt_heap` (8C4EA2E4) | dans le tas Shinobi | 0x10000 | idem (`new THeap(0x10000, 16)`) | **prouvé** ; usage : particules (`TParticleOrbit_create`…, `build/src/game/`), probable |
| tas du lecteur asynchrone 8C477C08 `async_file_reader_heap` | dans le tas Shinobi | 0x4000, alignement 32 | 8C041344 `async_file_reader_init` | **prouvé** `tests/mwshc/units/str_TFileServer.cpp` |
| tampon temporaire 8C4737E4 `bml_tmp_buffer` | dans le tas Shinobi | 0x40000 | 8C03E604 `TmpBuf_init` | probable (`symbols/function-names.csv`) |
| pile | 8C00C000..8C00F400 | 0x3400 | marquée "SEGA" par `_INIT` | analyse certaine |

Observation sur le dump vierge `dumps/pso-ram.bin` (`symbols/globals.csv`) : `obj_heap` vaut
0x8CFFFFE0 et `tl_su` 0x8CF9FFD0 ; le tas d'objets est donc en haut de la RAM. Les couches sont
espacées de 0x30 octets, ce qui correspond à l'arrondi de `heap_alloc` pour 0x20 octets (§5.2).

### 5.2 `THeap` (premier bloc libre)

Structure de 0xC octets (**prouvé**, `tests/mwshc/units/THeap.cpp`) : `head` +0x00 (bloc
d'en-tête de taille 0), +0x04 inutilisé, `align` +0x08. Un bloc a un en-tête de 8 octets
`{next, size}` ; les blocs libres sont chaînés par adresse croissante.

| Adresse et nom | Rôle | Appelants |
|---|---|---:|
| 8C122A44 `THeap_operator_new` | `syMalloc(0xC)` | — |
| 8C122A50 `THeap_ctor` | `head = syMalloc(size)` mis à zéro ; un bloc libre de `size - 8` | — |
| 8C122A98 `THeap_dtor` | `syFree(head)` | — |
| 8C122AC8 `THeap_heap_alloc` | taille arrondie `(n + align + 7) & -align` ; premier bloc assez grand, découpé ; rend `bloc + 8` ou **0** | 1 155 |
| 8C122B0C `THeap_heap_zalloc` | `heap_alloc` puis `memset` à 0 | — |
| 8C122B3C `THeap_heap_free` | réinsère le bloc et fusionne avec ses voisins ; `free(0)` ignoré ; **aucun contrôle de double libération** | 1 127 |

Les nombres d'appelants viennent d'un comptage des appels nommés dans `build/decomp/`.

### 5.3 Allocateur Shinobi et enveloppes

| Adresse et nom | Rôle | Niveau |
|---|---|---|
| 8C379B88 `syMallocInit` | crée le tas système | analyse certaine (SDK) |
| 8C379C56 `syMalloc` / 8C379D24 `syFree` / 8C379F78 `syCalloc` | allocateur du SDK (appelé `malloc9` / `free9` dans les vieilles notes) | certain (`tests/mwshc/sdk/katana_r11b_libshinobi.c`) |
| 8C379BE6 `syMallocStat` | taille libre et plus grand bloc (lu par `debug_draw_heap_stats`) | analyse certaine |
| 8C011E9C `syMalloc_wrap_8C011E9C`, 8C011EA8 `syMalloc_wrap_8C011EA8`, 8C011ECC `syMalloc_wrap` | enveloppes de `syMalloc` (8C011ECC : 242 appelants) | **prouvé** `tests/mwshc/units/heap.cpp` |
| 8C011EB4 `sys_heap_calloc` | enveloppe de `syCalloc` | **prouvé** même fichier |
| 8C011EC0 `syFree_wrap_8C011EC0`, 8C011ED8 `syFree_operator_delete` | enveloppes de `syFree` (8C011ED8 sert d'`operator delete` à des classes qui ne dérivent pas de `TObject`) | **prouvé** même fichier |
| 8C18E3B4 `__nwa__FUl` / 8C18E370 `__dla__FPv` | `new[]` / `delete[]` du runtime Metrowerks | certain (`tests/mwshc/runtime_lib.c`) |

Règle pratique : un `TObject` (et ses dérivés) vit dans `obj_heap` ; un tampon de données (modèle,
texture, fichier) vit dans le tas Shinobi.

## 6. Fonctions, globales et structures clés (récapitulatif)

### 6.1 Fonctions les plus appelées du moteur

Comptage des appelants distincts dans `build/decomp/` (script de brouillon ; les appels virtuels et
par pointeur ne sont pas comptés) :

| Appelants | Adresse et nom |
|---:|---|
| 1 155 | 8C122AC8 `THeap_heap_alloc` |
| 1 127 | 8C122B3C `THeap_heap_free` |
| 406 | 8C03311C `TObject_dtor` |
| 365 | 8C0330E4 `TObject_ctor` |
| 242 | 8C011ECC `syMalloc_wrap` |
| 135 | 8C011EC0 `syFree_wrap_8C011EC0` |
| 117 | 8C03347C `TObject_all_parents_unqueued_for_destruction` |
| 96 | 8C38D456 `njWaitVSync` |
| 82 | 8C01C25C `get_current_sequence` |
| 63 | 8C0A7F14 `TObject_queue_destruction_safe` |
| 27 | 8C03373C `TMainTask_run_task` |
| 23 | 8C0337CC `TMainTask_render` |

### 6.2 Globales

| Adresse et nom | Type | Rôle |
|---|---|---|
| 8C42D600 `game_mode` | `GameModeState` (0x14) | séquences (§3.1) |
| 8C2EECB0 `game_mode_table` | `{init, run, release}[35]` | modes (§3.2) |
| 8C428D44 `frame_counter` | u32 | +1 par appel de `run` |
| 8C45C9C8 `main_task` | `TMainTask` | racine de la trame |
| 8C45C980 `tl_su` … 8C45C9A4 `tl_particle` | `TObject *` | couches |
| 8C45C9F4 `eor_task_root`, 8C45CA20 `vsync_task_root` | `TObject` | racines d'interruption |
| 8C45CA48 `tl_flags`, 8C45CA50 `tl_render_flags` | u32 | gel et masquage par couche |
| 8C4EA2E0 `obj_heap`, 8C4EA2E4 `alt_heap` | `THeap *` | tas d'objets |
| 8C428AF8 `debug_show_heap` | s32 | ≠ 0 : affiche les statistiques de tas |
| 8C42D618 `sofdec_init_prm` | s32 | mode vidéo passé à `system_init` |
| 8C42D63C `cm_character_active` | s32 | création de personnage en cours (bloque le reset logiciel) |

### 6.3 Structures

| Structure | Taille | Offsets clés | Source |
|---|---:|---|---|
| `TObject` | 0x20 | §4.1 | `tests/mwshc/tobject.cpp` |
| `TMainTask` | 0x20 | aucun champ propre ; +0x1C / +0x1E = durées | `tests/mwshc/tobject_size.cpp` |
| `THeap` | 0xC | `head` +0, `align` +8 | `tests/mwshc/units/THeap.cpp` |
| bloc de `THeap` | 8 + données | `next` +0, `size` +4 (en-tête compris) | idem |
| `GameModeState` | 0x14 | §3.1 | `tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` |
| `GameModeEntry` | 0xC | `init` +0, `run` +4, `release` +8 | idem |
| entrée de table de modules | 8 | `init` +0, `release` +4 | `tests/mwshc/units/gap_8C013620.cpp` |

## 7. Points d'accroche

1. **Nouvelle tâche par trame** : créer un objet dérivé de `TObject` sous une couche (`tl_07` pour
   un effet, `tl_00` pour un affichage de premier plan) ; son slot 1 sera appelé à chaque trame
   de jeu, son slot 2 au rendu. Allocation : 8C122AC8 `THeap_heap_alloc` sur 8C4EA2E0 `obj_heap`,
   puis 8C0330E4 `TObject_ctor(p, tl_07)` et une vtable à soi en +0x18. Mécanisme **prouvé**.
2. **Slot d'une vtable existante** : remplacer le mot du slot *n* (vtable + 8 + 4n) dans la zone
   `game_vtables` (8C26C140..8C28D390). Agit sur toutes les instances de la classe et des classes
   qui héritent du slot sans le redéfinir. Exemple : 8C26CA94 (slot 1 de `TMainTask`) contient
   8C03373C ; mais `TMainTask_run_task` est appelé **directement** par les fonctions de trame, pas
   par la vtable : ce mot n'a aucun effet.
3. **Littéraux d'appel** : le code Metrowerks appelle par `mov.l @(disp,PC),r0 ; jsr @r0`. Chaque
   site a son mot de pool. Exemple : dans 8C17BF14 `main_loop_run_frame`, le mot 8C17BF84 contient
   8C184B7C (`vmu_lcd_update`) ; le changer détourne cet appel seulement (désassemblage relu par
   `sh-elf-objdump`, analyse certaine).
4. **Fonctions vides appelées à chaque trame** : 8C011EEC `FUN_8c011eec` (4 octets, appelée par
   `TMainTask_render_shadows` et `game_mode_demo_frame`), 8C011EF4 `debug_printf_stub_8C011EF4`
   (appelée pour chaque nœud de l'arbre). Rediriger leurs mots de pool donne un crochet par trame
   (après le rendu) sans toucher aux boucles. **Prouvé** (vides : `tests/mwshc/families_p9.cpp`).
5. **`vsync_task_root`** : racine vide parcourue à chaque VSync. Y rattacher une tâche donne un
   rappel d'interruption. Voir piège 5.
6. **Tables de modules** (§4.8) : un mot nul ou une paire peut recevoir une fonction d'init ou de
   libération d'un mode. 8C313BEC (libération de `challenge_mode_area_init`) est nul.
7. **Table des modes** 8C2EECB0 : remplacer `run` d'un mode remplace sa boucle de trame entière.
8. **`debug_show_heap`** : écrire 1 en 8C428AF8 affiche taille libre, plus grand bloc et durées
   (`njPrint` aux lignes 4..7).

## 8. Pièges

1. **Pas de trame unique.** La séquence de trame est recopiée dans une vingtaine de fonctions
   (§3.3). Un crochet dans 8C0E7C9C `game_mode_offline_frame` ne tourne ni en ligne, ni en quête,
   ni dans les menus, ni pendant `loading_wait_frame`. Préférer un slot de tâche ou un littéral
   dans une fonction appelée par toutes les boucles (`TMainTask_run_task`, `snd_update_frame`).
2. **Pendant un chargement bloquant**, 8C105028 `loading_wait_frame` ne fait tourner que `tl_su`,
   `tl_07` et `tl_particle`. Une tâche de `tl_03` (joueurs) ou `tl_05` est figée.
3. **Destruction pendant le parcours.** `TObject_run_tasks` lit `next` avant `run_task`. Une tâche
   qui détruit directement son frère suivant provoque un accès à une mémoire libérée. Utiliser le
   bit 0x01 (destruction différée).
4. **`heap_alloc` rend 0** quand `obj_heap` (0x60000) est plein : la création est sautée sans
   message. `heap_free` ne détecte pas une double libération (corruption de la liste).
5. **Rappels d'interruption** : `vsync_callback` et `eor_callback_run_tasks` tournent
   (probablement) en interruption. Ne pas y allouer dans `obj_heap` ni y appeler du code non
   réentrant. 8C01C2A0 `eor_callback_run_tasks` ne fait que 8 octets (saut terminal) : pas de
   place pour un patch en place.
6. **Destructeur Metrowerks** : slot 0 reçoit r5 = drapeau ; 0 détruit sans libérer (objet
   statique ou membre), > 0 libère. Une vtable de patch doit respecter ce contrat.
7. **`name` n'est pas écrit par `TObject_ctor`** : un objet créé par un patch sans écrire +0x00 a
   un nom indéfini (lu seulement par le debug ; probable sans effet).
8. **Code partagé** : 8C1CC1F0 `frontend_mode_run` sert 13 modes ; 8C0C586C `game_mode_demo_frame`
   sert 7 modes ; les fonctions vides 8C0111C4 `TObject_run_task` / 8C0111C8 `TObject_render`
   sont dans des centaines de vtables. Patcher leur corps agit partout.
9. **Champs détournés de `main_task`** : +0x1E contient la durée du rendu, pas une taille.
10. **`tl_su` n'est pas vidé** par `TMainTask_tl_delete_children` : une tâche de `tl_su` survit aux
    changements de mode.

## 9. Modifier X → regarder Y

- Modifier la boucle d'un mode → 8C2EECB0 `game_mode_table` et la fonction `run` du mode (§3.2).
- Ajouter un traitement par trame → une tâche sous une couche (§7.1) ; sinon les littéraux des
  vingt fonctions de trame (§3.3).
- Changer l'ordre de mise à jour ou de rendu → 8C033498 `TMainTask_ctor` (ordre des couches) et
  `tl_flags` / `tl_render_flags`.
- Geler ou masquer une couche → 8C45CA48 `tl_flags` / 8C45CA50 `tl_render_flags` (bit = rang).
- Détruire un objet proprement → bit 0x01 de `flags` (+0x04).
- Manque de mémoire d'objets → 8C033498 `TMainTask_ctor` (taille 0x60000 de `obj_heap`).
- Initialisation globale → 8C01BC98 `game_system_init`.

## 10. Zones inconnues

- Cadence exacte (30 ou 60 images par seconde en jeu) et comportement d'une trame lente :
  inconnu ; lire la valeur par défaut de `njSetWaitVsyncCount` dans `build/src/sdk/ninja.c`.
- Contexte exact des rappels VSync / fin de rendu (interruption ou non, sauvegarde de FPSCR) :
  hypothèse ; lire `njSetVSyncFunction` et les gestionnaires 8C37923C `syIntBrkRteRte`.
- Rôle des bits 0x04 et 0x08 au-delà du gel, et du champ `id` (+0x06) : inconnu.
- Rôle exact des modes numérotés (2, 8, 10..14, 28..34) : à lire dans leurs `init`.
- Écrivains de `tl_flags` et `tl_render_flags` : aucun trouvé (peut-être du code de debug retiré).
