# Phase 76, lot 1 : TPlyItem et TQuestVmDownLoadServer (neuves)

## Point d'étape (fin du lot)

- **TPlyItem** (neuve) : `tests/mwshc/units/TPlyItem.cpp` créé (`@unit-partial`), 4 → **53/57**
  (+49). Restent 8C169FA0, 8C16B320, 8C16B8C0, 8C16B9B4.
- **TQuestVmDownLoadServer** (neuve) : `tests/mwshc/units/TQuestVmDownLoadServer.cpp` créé
  (`@unit-partial`), 7 → **51/70** (+44). Restent 19 fonctions (liste plus bas).
- Total : **+93 fonctions**. Aucune unité complétée. Patterns : **P8.900 à P8.909** (docs/45).
- `tools/run_proofs.sh` (worktree) : 1 211 fichiers, 0 échec, 11 439 fonctions recompilées.
  `check_proofs_symbols.py -v` : 0 contradiction.
- `symbols/proofs.csv` non modifié (consigne).

## TPlyItem (8C1698B0-8C16C2E4)

- Classes : `TItemList` (vtable 8C27B6F0, 0x24 octets, objet en +0x20) ; `TPlyItem` (vtable
  8C27B6C8, 0x1B4 octets) : nombre d'objets `short` +0x20, file de lâchers +0x24 (sous-objet
  `vt8C27B6E4` < `vt8C27156C` < `vt8C271578`, vptr en +0x24 du sous-objet ; tableaux de 8
  emplacements +0x04, points +0x28, entrées de 0x1C +0xA8), liste racine +0x1AC, liste +0x1B0 ;
  tâches de lâcher `TItemDropTask` (8C27B6AC, 0x58) et ses filles `TTecLukerPosSearch` (8C27B690),
  `TItemDropFromPlayer` (8C27B674), `TItemDropFromData` (8C27B658).
- Prouvées (49) : constructeur et `set_item` de `TItemList` ; les dix parcours récursifs
  (8C16990C, 8C169A04, 8C169B10, 8C169C20, 8C169D24, 8C169EC8, 8C16A10C, 8C16A1FC, 8C16A2E0,
  8C16A65C) ; constructeur, destructeur et destructeur du sous-objet (8C16A440, 8C16A548,
  8C16A504) ; toutes les fonctions de `TPlyItem` de 8C16A5B8 à 8C16B234 ; tri 8C16B2D0,
  constructeur d'entrée 8C16B604, 8C16B610, 8C16B650, 8C16B65C, 8C16B6C0, 8C16B710 ; tâches de
  lâcher 8C16B774, 8C16B85C, 8C16BC58, 8C16BCCC, 8C16BD4C, 8C16BEAC, 8C16BF20, 8C16C0BC, 8C16C114,
  8C16C190, 8C16C24C.
- Formes notables :
  - `#pragma inline_depth(3)` en tête : le constructeur déplie trois constructeurs de base du
    sous-objet ; le destructeur (`TPlyItem::~TPlyItem() {}`) déplie trois destructeurs ;
  - parcours : `F` hors ligne + copie inline explicite d'un niveau + copie naturelle pour les
    fonctions de `TPlyItem` (P8.900) ; `get_item()` en `if (!x) return 0; return m;` (P8.901) ;
  - `item_dll_compare_ex` a un troisième argument nul (P8.906) ; `(short)get_equip_slot()` (P8.907) ;
  - tâches : accesseurs `slot(i)`, `hit(i)`, `entry(i)`, `release()` (P8.902) ; `switch` avec
    `case 0: return;` (P8.903) ; constructeurs gardés appelés par `#pragma auto_inline off` et
    copie explicite de `setup_ring` (P8.904) ; `return;` dans le constructeur (P8.905) ;
  - `consume_item` et `drop_item_to_floor` : `if (count - n > 0) remove_count(n); else …` ;
  - `char_inventory_remove_by_id` : `long i;` en tête, `if (n <= 0) memset … else memcpy …` ;
  - boucles indice + pointeur : `p++, i++` (pointeur d'abord) dans le tri et 8C16B710.
- Impasses :
  - **8C169FA0** `collect_equipped` (parcours) : 4 octets (r10/r11 de `ok` et `it` permutés au
    premier niveau). Essais : quatre ordres de déclaration, `ok` dans la boucle, forme naturelle
    (dépliage excessif). `permute.py` : 2 925 essais en 180 s, meilleur écart 4 octets.
  - **8C16B320** `build_sort_array` (606 octets) : premier jet ~620 octets d'écart (cadre de pile de
    8 octets en trop, registres). Essayé : bornes `> 30 || < 1`, `!(< 31 && > 0)`. Non poursuivi.
  - **8C16B8C0** `item_drop_find_colliding_object` et **8C16B9B4** `item_drop_task_update` (594) :
    non tentées (copies de structures de collision, gros corps).

## TQuestVmDownLoadServer (8C22C354-8C22EFEC)

- Classes : `TItemTexLoad` (8C284354, 0x44) ; `TAdRicoRing` (8C28438C, 0x74) ; `TAdRicoRingCtrl`
  (8C284370) ; `TWindowLoadItemTexture` (8C2843A8, 0x74, base `TWindowBase`) ;
  `TQuestVmDownLoadServer` (8C2843C8, 0x9C). Entrées de fichiers VM : trois structures de 0x3C
  octets (en-tête, taille +0x34, tampon +0x38) en 8C516E50, 8C516E8C, 8C516EC8 ; graines du
  chiffrement en tableau `vm_quest_cipher_seeds[2]` (8C516FF0, l'image lit la seconde en `@(4,rN)`).
- Prouvées (44) : `TItemTexLoad` (8C22C38C à 8C22C658, 8 fonctions) ; `TAdRicoRing::run_task`,
  `advance_spin`, `render` ; `TAdRicoRingCtrl::run_task`, `set_part_positions` ;
  `TWindowLoadItemTexture` (8C22CEF8 à 8C22D1DC, 7 fonctions) ; `vm_quest_download_init`,
  `_release`, 8C22D314, `vm_quest_file_encrypt`, `_decrypt`, `vm_quest_crc32` ; constructeur,
  destructeur et 16 états de `TQuestVmDownLoadServer` (8C22E1CC, 8C22E6A0, 8C22E710, 8C22E8A8,
  8C22E910, 8C22EB18, 8C22EB80, 8C22EC20 à 8C22EFEC).
- Formes notables :
  - `run_task` de `TItemTexLoad` : `switch (ADXF_GetStat(h))` avec `case 3` d'abord, puis
    `case 1: case 4:`, `case 2: break;` (ordre des blocs = ordre des `case`, P8.867) ;
  - `request_file` : condition positive `id >= 0 && 277 > id && file_buffer != 0` et une seule
    sortie ; `get_texlist` et `item_tex_load_request_for_item` sous `auto_inline off` (P8.904) ;
  - `finish_load` : `TmpBufTag tag = item_tex_load_tag;` (copie octet par octet de 12 octets) ;
  - `TAdRicoRing::run_task` : prédicat `has_flag(m)` (P8.909) ; `!(fade_value > -1.0f)` ;
    `advance_spin` : `fade_value += …` avant `float *a = &aux_fade_x;` ;
  - crc32 : pointeur local `unsigned char *b` (P8.908) ;
  - serveur : `quest_vm_download_server = this;` avant `vm_quest_download_active = 0;` (P8.871) ;
    `if (vm_quest_download_active) … else state = 1;` ; `if (state == 0 || state == 0x15) return;` ;
    aides inline `release_save_buffer()`, `enable_drive_menu()`.
- Impasses :
  - **8C22C74C** constructeur de `TAdRicoRing` : `this` en pile (P3.5) ; mwshc hisse aussi le
    décalage 80 (`model`) en r7 et sauve r13. Un essai.
  - **8C22CD70** / **8C22CE04** fondus de la paire : 17 à 21 octets (r5/r6 permutés entre l'anneau
    et le masque 0xFFFFFFFE). Essais : `has_flag`, déclarations en tête (trois ordres).
  - **8C22D9CC** `vm_quest_file_check_crc` : boucle CRC dépliée explicitement, 10 octets (indices
    i/j et registre de base). Essais : `i[a]`, quatre ordres de déclaration.
  - Non tentées : 8C22CA04 (constructeur de `TAdRicoRingCtrl`), 8C22CB5C (`render`, 418),
    8C22D3E4 (470), 8C22D620 (356), 8C22DBDC (`run_task`, 336), 8C22DDF0, 8C22DEBC, 8C22DFC0,
    8C22E104, 8C22E230, 8C22E32C, 8C22E45C, 8C22E558, 8C22E760, 8C22E990.

## permute.py

- Un appel : 8C169FA0 (`--jobs 2 --max-minutes 3`), 2 925 essais, pas de correspondance
  (4 octets).

## Points à vérifier par l'agent principal

- **8C22D314** `TQuestVmDownLoadServer_free_buffers` : ne lit pas `r4` (aucun `this`) ; le nom de
  classe est sans fondement (P4.29). La source l'écrit `vm_quest_download_free_all()`.
- **8C16B85C** `TTecLukerPosSearch_setup_ring` : les champs sont ceux de `TItemDropTask`, et
  `TItemDropFromPlayer` déplie la même méthode : rattachement à la base plutôt qu'à la fille.
- **8C16C114** `TTecLuker_spawn_effect` : `this` est l'objet de recherche `vt8C27156C` (champ
  +0x108 de `TTecLuker`), pas un `TTecLuker`. Le champ `TTecLukerPosSearch` +0x58 (`tec_luker`,
  `TTecLuker *`) pointe sur ce même objet.
- **8C16A504** `ply_item_inventory_dtor` : destructeur virtuel du sous-objet `vt8C27B6E4` (file de
  lâchers, servie par `item_drop_queue_add`/`_add_many`), pas d'un inventaire.
- `TPlyItem` +0x20 (`item_count`) est signé (`short`) : comparé `> 30` et `< 1` après `exts.w`.
- `TItemDropTask` +0x20..+0x23 sont des `signed char` (`exts.b`) ; `TWindowLoadItemTexture` +0x68
  aussi.
- Les noms de source (`discard_all`, `remove_type`, `export_items`, `vm_quest_download_free_all`…)
  ne sont pas des propositions de renommage.

## Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 211 fichiers, 0 échec, 0 erreur,
  11 439 fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (0 ouverte).

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 93 prouvées (`random.seed(2026)`, `random.sample`), relues
contre la sortie de `mw_compare.py` et le nom de `symbols/functions.csv` :
8C1698B0, 8C16A2E0, 8C16A548, 8C16A65C, 8C16B0F4, 8C16B234, 8C16BC58, 8C22C500, 8C22C658, 8C22CEF8,
8C22D02C, 8C22D0B0, 8C22D27C, 8C22D314, 8C22D8C0, 8C22DA5C, 8C22DB14, 8C22E6A0, 8C22E710, 8C22EB18.
Résultat : **20/20 MATCH**, adresses conformes au recensement. Une remarque de nommage (8C22D314,
ci-dessus).

## Usage

- Environ 600 k jetons, un appel de `permute.py`.
