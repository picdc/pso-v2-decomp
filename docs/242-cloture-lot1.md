# Phase 139, lot 1 : corrections de `symbols/` (US1)

Source : la fin de `docs/arch/README.md` et le complément du lot 2 (relecture de `docs/arch/`).
Chaque point est relu dans `build/baserom.bin` (adresse − 0x8C000000), dans les preuves de
`tests/mwshc/` ou dans `build/decomp`. Rien n'est commité. Aucune passe de reconstruction lancée.

## Bilan

| Point | Verdict | Fichiers |
|---|---|---|
| 8C26D6EC nommée `THunterGuildSeqOnlineTask` | corrigé (et 3 cas de même nature) | `symbols/vtable-class-fixes.csv` (nouveau), `tools/find_vtables.py`, `tools/pso_gc_match.py`, `symbols/vtables.csv` |
| 8C26D23C et 8C26C4FC sans classe | corrigé | idem |
| Anciens noms dans `proofs.csv` | corrigé : 1 852 lignes | `symbols/proofs.csv` |
| Champs +0x20 et +0x64 de `TQuestThread` | corrigé à la source | `symbols/analysis-fields.csv` (+ `field-names.csv`, `class-fields.csv`, `types/classes.h` régénérés) |
| 7 tables sans nom | nommées (+ 5 voisines) | `symbols/globals.csv` |
| 8C2FA308 `enemy_create_tables` | gardée | — |
| `text_escape_value_table` | déplacée en 8C290020 u32[9] | `symbols/globals.csv`, `analysis-names.csv`, `function-names.csv` |
| Taille de 8C048F80 | réfutée : la taille est juste | — |
| Fin de `game_text`, nombre de vtables | note corrigée ; borne gardée | `tools/memory_map.py`, `symbols/memory-map.csv` |
| Slots 45, 48, 49 de `TObjAction` | noms de `symbols/` gardés | — |

## 1. Vtables : nom de classe de `symbols/vtables.csv`

### D'où vient le nom

- `tools/find_classes.py` lit les dumps. Pour chaque objet, il apparie le nom (`m_name`, +0) et la
  vtable (+0x18). Si un nom est vu avec plusieurs vtables, il garde celle qui a le plus de slots.
  Résultat : `symbols/classes.csv`.
- `tools/find_vtables.py` recopie ce nom dans la colonne `class` de `symbols/vtables.csv`.
- `tools/class_hierarchy.py` fait le travail statique (constructeurs, chaînes de destructeurs, noms
  d'analyse). Sa sortie `symbols/class-hierarchy.csv` est juste. `--validate` signale déjà les
  écarts : « DESACCORD … nom residuel du heap ».
- Un objet libéré garde son ancien `m_name` dans le tas. Le constructeur de 8C26D6EC (8C052214)
  n'écrit pas `m_name` : un objet de cette base peut donc porter le nom d'un objet mort. La règle
  « le plus de slots » a choisi 8C26D6EC (15 slots, 14 objets) plutôt que la vraie vtable
  8C283640 (5 slots, 4 objets).

### Consommateurs de la colonne `class`

`tools/ghidra/ApplyVtables.java` (étiquette `vtable_<Classe>`, commentaire « Virtual method of: … »
sur chaque méthode, nom de repli `Classe_vNN`), `tools/pso_gc_match.py` (étiquette « dumps »,
confiance `certain`), `tools/arch_check.py`, `tools/coverage.py` (seulement sans hiérarchie).
`class_hierarchy.py` ne lit pas cette colonne : pas de boucle.

### Correction

- Fichier manuel `symbols/vtable-class-fixes.csv` (vtable,class,provenance,confidence,note), 10
  lignes. `find_vtables.py` remplace le nom des dumps par celui-ci. Il s'arrête si une ligne
  contredit `symbols/class-hierarchy.csv`.
- Remplir les 989 vtables sans nom depuis la hiérarchie a été écarté : ~27 000 lignes de
  commentaires changeraient dans `build/decomp`, et des noms de repli `vt8C…_vNN` aussi.
- `pso_gc_match.py` lit désormais l'étiquette « dumps » dans `symbols/classes.csv` (même premier nom
  qu'avant). Sinon les noms corrigés passeraient en `certain`. Vérifié : `method-names.csv`
  régénéré est identique à l'octet.

| Vtable | Avant | Après | Preuve (image) |
|---|---|---|---|
| 8C26C4FC | (vide) | `TObjEnemy` | ctor 8C012008 : vtable en 8C012014, `m_name` = *8C2EE670 → « TObjEnemy » |
| 8C26D23C | (vide) | `TObjAction` | ctor 8C043774 : vtable en 8C043786, pas de `m_name` ; variable orpheline 8C2FD600 → « TObjAction » |
| 8C26D6EC | `THunterGuildSeqOnlineTask` | `TObjColli` | ctor 8C052214 : vtable en 8C052220, pas de `m_name` ; variable 8C2FEB50 → « TObjColli » |
| 8C283640 | (vide) | `THunterGuildSeqOnlineTask` | ctor 8C208818 : vtable en 8C208824, `m_name` = *8C3417A0 → « THunterGuildSeqOnlineTask » |
| 8C26C780 | `TLoadCtrl` | `TOnlineIdleWatch` | ctor 8C01B568 n'écrit pas `m_name` ; nom de rôle de `analysis-classes.csv` |
| 8C27D714 | (vide) | `TLoadCtrl` | ctor 8C18A35C : `m_name` = *8C3258B0 → « TLoadCtrl » |
| 8C273CF4 | `TFogCtrl` | `TObjEneDD_Damage` | ctor 8C0F37C4 n'écrit pas `m_name` |
| 8C276844 | (vide) | `TFogCtrl` | ctor 8C121A88 : `m_name` = *8C31D708 → « TFogCtrl » |
| 8C27DCEC | `TWindowSubStatusDisp` | `TItemTextureRequest` | ctor 8C194304 n'écrit pas `m_name` |
| 8C27DD6C | (vide) | `TWindowSubStatusDisp` | ctor 8C194594 : `m_name` = *8C325E10 → « TWindowSubStatusDisp » |

Chaque ligne donne le même nom que `symbols/class-hierarchy.csv`. Les 4 cas « nom résiduel » sont
les 4 DESACCORD de `class_hierarchy.py --validate`. Les deux autres écarts (8C26FC90, 8C2753DC) sont
des noms hérités à l'exécution : le nom des dumps y est le vrai `m_name`. Ils sont gardés.

Non corrigé : `symbols/classes.csv` reste l'observation brute des dumps (il garde
`THunterGuildSeqOnlineTask` sur 8C26D6EC). Le fichier de preuve
`tests/mwshc/units/THunterGuildSeqOnlineTask_8C052214.cpp` porte encore l'ancien nom. Il est hors de
ce lot : un renommage est à décider.

Effet à la prochaine passe : `build/decomp` change seulement les commentaires « Virtual method of: »
et « Hierarchie: ancien nom » des méthodes de ces 10 vtables.

## 2. `symbols/proofs.csv` : colonne `item`

- `docs/14-proofs.md` : `item` est l'entrée `item` de `symbol_file` confirmée à `address`. Le
  fichier est tenu à la main et complété par `tools/phase_rows.py`, avec le nom de l'époque.
- Aucun outil ne lit `item` : `tools/proofs_lib.py`, `tools/name_functions.py` et `tools/arch_check.py`
  lisent seulement `address`, `symbol_file` et `proof_file`. `tools/check_proofs_symbols.py` lit les
  étiquettes `@addr` des preuves, pas `proofs.csv`.
- Décision : `item` suit le nom courant, car c'est le sens de la colonne (« l'entrée de
  `symbol_file` »). La colonne `hypothesis` garde l'histoire.

Recensement des différences (`symbol_file` → référence) :

| `symbol_file` | Lignes | Différentes | Action |
|---|---|---|---|
| `symbols/functions.csv` | 19 508 | 1 689 | nom de `functions.csv` |
| `symbols/class-hierarchy.csv` | 710 | 160 (`vt8C…` devenues nommées) | classe dont l'adresse est ctor ou dtor |
| `symbols/function-names.csv` | 3 | 3 | nom de `function-names.csv` |
| `symbols/method-names.csv` | 12 | 0 | — |
| `symbols/globals.csv` | 28 | 0 (7 adresses de fonctions : rien à comparer) | — |
| autres (`class-fields.csv`, `types/*.h`, `signatures.csv`, runtime) | 87 | non comparables (champs, types, noms ELF) | gardées |

1 852 lignes changées (dont 8C05C2D4 `TObjEneDD_ST_find_target`, ancien `TObjEneRe2Flower_v109`).
Remplacement du seul 3e champ ; guillemets et reste de la ligne gardés. Script et liste :
`pso/scratch/p139/lot1/refresh_proof_items.py` et `proof-items-changed.csv` (adresse, fichier,
ancien, nouveau). Une passe qui renomme des fonctions rendra la colonne de nouveau périmée.
Relancer le script dans ce cas.

## 3. Champs de `TQuestThread`

La source est `symbols/analysis-fields.csv` (`tools/field_names.py` → `field-names.csv` →
`tools/class_layouts.py` → `class-fields.csv`, `types/classes.h` → `build/src/include/types.h`).

- Preuve `tests/mwshc/units/TQuestThread.cpp` : `TQuestThread` = `TObject` + `QuestThreadState st`
  en +0x20 + `f_00A4`. Preuve `tests/mwshc/units/unit_8C16C328.cpp` : 8C16C3AC
  `quest_context_load` lit `c->code` (+0) dans `quest_bytecode`.
- **+0x20** : `menu_window` → `bytecode`. 8C174820 `TQuestThread_get_menu_choice` reçoit
  `st.name_select` (`TObjItemNameSelect`, menu en +0x20), pas le fil (preuve, lignes 767 et 898).
- **+0x64** : `list_window` supprimé. 8C174B68 `TQuestThread_is_list_confirmed` et 8C174B8C
  `TQuestThread_get_list_value` reçoivent `st.ok_window` (`TObjItemOKWindow`, dont +0x64 est déjà
  nommé `yes_no_menu`). Dans le fil, +0x64 tombe dans la pile d'appels du contexte (+0x30..+0x6F).
  Le champ reste en `f_0064` (accès de code attribués par le nom des fonctions).
- La note de +0xA4 `exec_status` cite `&bytecode`.

Régénéré dans le worktree (`field_names.py`, `class_layouts.py`, `--check` OK) : seules les lignes de
`TQuestThread` changent (5 lignes de CSV, 2 de `classes.h`).

À décider (hors lot, touche `tests/`) : les trois fonctions 8C174820, 8C174B68, 8C174B8C ont le
préfixe `TQuestThread_` mais leur `this` est une fenêtre. Un nom de classe différent créerait une
contradiction `classe` avec la preuve (`extern "C" TQuestThread_…`). Il faudrait renommer dans la
preuve aussi.

## 4. Tables sans nom → `symbols/globals.csv`

`symbols/data-tables.csv` est régénéré par `tools/data_tables.py` depuis une liste fixe, avec une
source indépendante (newserv, disque) : une ligne ajoutée à la main serait effacée. Les tables vont
donc dans `globals.csv`, en `u32[N]`, provenance `analysis`, confiance `probable`. Chaque note cite
la valeur de `dumps/pso-ram.bin` (identique à l'image pour toutes : vérifié octet à octet). Aucun nom
ne vient des dumps patchés.

| Adresse | Nom | Type | Preuve dans le code |
|---|---|---|---|
| 8C2F8CA8 | `area_object_asset_lists` | u32[18] | pool de 8C033F14 `area_load_object_assets` et `area_release_object_assets` ; 18 pointeurs puis 0 |
| 8C2FA8F4 | `area_enemy_asset_lists` | u32[18] | 8C03C730 `area_load_enemy_assets` : `shll2` zone puis `mov.l @(r0,r4)` ; 18 pointeurs puis 0 |
| 8C313BE8 | `offline_game_init_table` | u32[70] | 8C0E7AB4 `game_mode_offline_init` : r4 = 8C313BE8, r5 = 0x118, appel 8C013620 `call_init_table` |
| 8C31BC48 | `online_game_init_table` | u32[66] | 8C114FA4 `game_mode_online_init` : r4 = 8C31BC48, r5 = 0x108, `call_init_table` |
| 8C31BD50 | `online_floor_change_init_table` | u32[16] | 8C115660 `game_mode_online_change_floor` : r4 = 8C31BD50, r5 = 64, `call_init_table` |
| 8C322D40 | `item_class_create_funcs` | u32[5] | 8C1635AC `item_create_from_item_data` (`tests/mwshc/units/areas_8C1630BC.cpp`) et 4 autres lecteurs |
| 8C322D54 | `str_ItemDLL_dll` | char[12] | « ItemDLL.dll », pool de 8C1630F8 dans `item_system_init` |
| 8C322D60 | `TPhotonFarlla_motion_table` | u32[8] | pool de 8C16444C dans `TPhotonFarlla_ctor` (`motion_table`) |
| 8C3235C8 | `quest_opcode_table` | u32[1024] | 512 × {décodeur, gestionnaire} ; pool de 8C16C658 `quest_thread_execute` et de 19 `qop_getargs_*` |
| 8C325B60 | `main_menu_subpage_of_1` | u32[12] | pointée par l'entrée 1 de la page racine ; identifiants 6 7 18 8 10, fin 22 |
| 8C325B90 | `main_menu_subpage_of_3` | u32[12] | pointée par l'entrée 3 ; identifiants 11 12 9 13 14, fin 22 |
| 8C325BC0 | `main_menu_root_page` | u32[14] | r5 de 8C18CC3E dans `TWindowMainMenu_open` ; `main_menu_defs` dans `tests/mwshc/units/TWindowMainMenu.cpp` |

`item_armor_subtype_handler_table` (8C322D30) passe de u32[13] à u32[4] : le code l'indexe par
`data1[1]` (0 nul, armure, bouclier, unité). L'ancien u32[13] couvrait 8C322D40, la chaîne et la
table de mouvements. Les deux nouvelles globales 8C322D54 et 8C322D60 gardent les accès de
`item_system_init` et `TPhotonFarlla_ctor` couverts.

Vérifié : aucune globale ni table de `data-tables.csv` ne recouvre ces plages.

8C2FA308 `enemy_create_tables` est gardée : provenance newserv `certain`, 122/122 entrées
conformes, 6 lecteurs dans le code (8C0900CE `enemy_create_by_type`, 8C09E364
`enemy_create_table_find`…), 18 pointeurs relus dans l'image.

## 5. Complément du lot 2

### 5.1 `text_escape_value_table` : confirmé, déplacée

- 8C04BD8C `text_parse_escape_codes` charge 0xFFFFFF40 et 8C290020 (8C04BD94), puis lit
  `8C290020 + 4 × c − 0xC0`, c'est-à-dire l'indice `c − '0'`. La preuve
  `tests/mwshc/units/TNECFontEORFunction.cpp` déclare `@sym 8C290020 text_escape_value_table` et lit
  `text_escape_value_table[s[1] - '0']`.
- 8C290020 : FF000000 FF0000FF FF00FF00 FF00FFFF FFFF0000 FFFF00FF FFFFFF00 FFFFFFFF FFFF8080, puis 0
  en 8C290044 et `area_name_index_table` en 8C290048. Nouvelle ligne : 8C290020 u32[9]
  (`pso-ram.bin=0xFF000000`).
- 8C28FF60 n'est que la base apparente calculée par Ghidra (8C290020 − 0xC0). Ses 36 mots n'ont
  aucune référence. Pas de nouvelle globale à cette adresse. Le DAT_ de l'export pourra réapparaître.
- Notes de 8C04BD8C (`analysis-names.csv`, `function-names.csv`) mises à jour.
- **`docs/arch/37-menus.md` cite 8C28FF60 4 fois** (lignes 481, 594, 647, 701) : `arch_check` y
  trouve 3 erreurs. Remplacer par 8C290020, « u32[9] » et « 9 entrées '0'..'8' ».

### 5.2 Taille de 8C048F80 : réfutée

`symbols/functions.csv` donne le nombre d'adresses du corps Ghidra (code seul ;
`tools/ghidra/ExportFunctions.java`, `getBody().getNumAddresses()`). La preuve
(`tests/mwshc/units/TObjAction_8C043774.cpp`) couvre l'étendue de l'objet : code, pools, tables de
saut et bourrage, de 8C048F80 à 8C04A798 (6 168 octets, `MATCH` dans le journal des preuves).
`tools/check_bodies.py` (fonction `reached`) trouve 2 334 instructions atteintes dans cette étendue,
soit 4 668 octets : exactement la taille de `functions.csv`. Le reste (1 500 octets) est fait de
pools et de tables (par exemple la table de saut de 8C0491C0 en 8C0491C4). `check_bodies.py --check`
sur le journal du dépôt principal : OK. Pas de correction.

### 5.3 Fin de `game_text` et nombre de vtables

- Le dernier `rts` est en 8C26C13E (fin de 8C26BFF0 `TObjCMCheck_update`). Son créneau de retard est
  en 8C26C140, un mot nul en 8C26C142, puis le pool de la fonction dès 8C26C144 (8C428D48…).
  Le corps Ghidra (338 octets) contient déjà le créneau.
- La borne 8C26C140 est une constante de ~20 outils (`find_vtables.py`, `class_hierarchy.py`,
  `name_functions.py`, `check_globals.py`, `function_bounds.py`…). La déplacer change le découpage
  Ghidra et ces outils en fin de projet, pour 2 octets. **Borne gardée**, note corrigée.
- Note de `game_vtables` : 1 147 vtables (`symbols/vtables.csv`), première en 8C26C3F0.
- `tools/memory_map.py` (COARSE) et `symbols/memory-map.csv` : seules les deux notes changent. Le CSV
  a été édité à la main, pas régénéré : sans `build/disc/disc-image.bin` dans le worktree,
  `memory_map.py` découpe autrement `sdk_text`. `SetupMemory.java` ne lit pas la note.

### 5.4 Slots 45, 48, 49 de `TObjAction` : noms de `symbols/` gardés

Corps de base (`build/decomp/8C04xxxx.c`) :

| Slot | Corps | Ce qu'il fait |
|---|---|---|
| 45 | 8C045A00 `TObjAction_update_paralysis` | bit 0x4000 : décompte `stun_status_frames` ; bit 2 : décompte `permanent_status_frames`, particule 0x26, SE 0xC, rétablit l'esquive à la fin |
| 48 | 8C045D34 `TObjAction_update_freeze` | bit 0x20 : décompte `temporary_status_frames`, SE 0xF, efface les bits 0x3C à la fin |
| 49 | 8C045DE8 `TObjAction_update_shock` | bit 4 : décompte, particule 0x21, SE 0x10, efface à la fin |

Ces méthodes écrivent (compteurs, drapeaux, `cur_evp`). Ce ne sont pas des lectures. `update_*` est
juste. La valeur rendue (1 tant que l'état dure) explique l'usage de la preuve
`tests/mwshc/units/TObjEneBm3FlyNest.cpp` (`is_frozen() | is_shocked() | is_paralyzed()`). Les noms
de la preuve sont des déclarations locales sans effet sur les octets. Ils associent en plus 45 au
gel et 48 à la paralysie, à l'inverse des bits. Garder `update_paralysis` (45), `update_freeze` (48)
et `update_shock` (49) de `symbols/slot-names.csv`. `docs/arch/30-jeu.md` est juste. À renommer dans
la preuve si on veut (hors lot).

## Renommages qui touchent `docs/arch/`

| Adresse | Ancien | Nouveau | Où |
|---|---|---|---|
| 8C28FF60 → 8C290020 | `text_escape_value_table` (u32[36]) | `text_escape_value_table` (u32[9], 8C290020) | `37-menus.md` 481, 594, 647, 701 (3 erreurs `arch_check`) |
| 8C322D30 | `item_armor_subtype_handler_table` u32[13] | même nom, u32[4] | `33-objets.md` (si la taille est citée) |
| 8C26D6EC | vtables.csv : `THunterGuildSeqOnlineTask` | `TObjColli` | `30-jeu.md` 471, `35-cartes.md` 482 et 803 (le piège « vtable mal nommée » n'existe plus) |
| 8C26D23C, 8C26C4FC | vtables.csv : (vide) | `TObjAction`, `TObjEnemy` | `README.md` 57-62 (liste à clore) |
| `TQuestThread` +0x20 | `menu_window` | `bytecode` | `36-quetes.md` 798-801 (piège 13) |
| `TQuestThread` +0x64 | `list_window` | `f_0064` (sans nom) | `36-quetes.md` 798-801 |

Nouveaux noms pour des adresses citées sans nom (à ajouter après l'adresse, optionnel) :

| Adresse | Nom | Où |
|---|---|---|
| 8C31BC48 | `online_game_init_table` | `10-moteur.md` 384, `00-index-modifier.md` 42, `30-jeu.md` 32 et 44 |
| 8C313BE8 | `offline_game_init_table` | `10-moteur.md` 383 et 389, `00-index-modifier.md` 42, `30-jeu.md` 48 et 199 |
| 8C31BD50 | `online_floor_change_init_table` | `10-moteur.md` 387, `35-cartes.md` 145, 158, 357, 863 |
| 8C3235C8 | `quest_opcode_table` | `00-index-modifier.md` 48, `36-quetes.md` 63, 223, 505, 512 |
| 8C325BC0 | `main_menu_root_page` | `00-index-modifier.md` 50, `37-menus.md` 403, 409, 626, 694 |
| 8C325B60, 8C325B90 | `main_menu_subpage_of_1`, `main_menu_subpage_of_3` | `37-menus.md` 409-411, 626 |
| 8C2FA8F4 | `area_enemy_asset_lists` | `35-cartes.md` 111, 191, 763, 838, 863 ; `32-ennemis.md` 684 |
| 8C2F8CA8 | `area_object_asset_lists` | `35-cartes.md` 111, 763, 838, 863 |
| 8C322D40 | `item_class_create_funcs` | `33-objets.md` 59, 72-73, 320 |
| 8C322D54, 8C322D60 | `str_ItemDLL_dll`, `TPhotonFarlla_motion_table` | — |

Les 1 852 changements de `proofs.csv` ne renomment rien : `arch_check` ne lit pas `item`.

## Contrôles (worktree `pso/wt/p139-1`)

| Contrôle | Résultat |
|---|---|
| `python3 tools/check_globals.py` | `check_globals: OK (0 erreurs)` ; 6 015 globales, 0 erreur de format, 0 erreur de relation |
| `python3 tools/check_proofs_symbols.py --check` | contradictions : 0, 0 ouverte, 0 exception périmée |
| `python3 tools/check_types.py` | `check_types: OK (0 erreurs)` |
| `python3 tools/class_hierarchy.py --validate` | code 0 ; `class-hierarchy.csv` inchangé (point fixe) |
| `python3 tools/find_vtables.py` (2 fois) | 1 147 vtables, 10 corrigées ; sortie stable |
| `python3 tools/pso_gc_match.py` | `method-names.csv` inchangé |
| `python3 tools/field_names.py`, `class_layouts.py`, `class_layouts.py --check` | code 0 ; seules les lignes de `TQuestThread` changent |
| `python3 tools/check_bodies.py --check` (journal du dépôt principal) | OK |
| `python3 -I tools/data_tables.py --check` | non concluant : `build/disc/iso-listing.txt` absent du worktree. Recouvrement globales/tables vérifié à part : 0 |
| `python3 tools/arch_check.py docs/arch/*.md` | 0 erreur partout sauf `37-menus.md` : 3 erreurs (8C28FF60, voir plus haut) |

Journaux : `pso/scratch/p139/lot1/check_globals.log`, `check_proofs_symbols.log`,
`check_types.log`, `class_hierarchy.log`.

À relancer à l'intégration avec le disque : `data_tables.py --check`, `memory_map.py --check`, puis
les passes complètes (`build/decomp` change : commentaires de vtables, champs de `TQuestThread`,
nouvelles globales).

## Auto-contrôle

20 lignes de `proofs.csv` changées, tirées au hasard (graine 2026), relues : pour chacune, l'étiquette
`@addr` existe dans le fichier de preuve cité, et le nouvel `item` est le nom courant (`functions.csv`)
ou la classe de la hiérarchie dont l'adresse est ctor ou dtor. **20/20.** Les 10 lignes de
`vtable-class-fixes.csv` ont été relues une par une dans l'image (pose de la vtable, `m_name`, chaîne).
Les 13 globales nouvelles ou modifiées ont été relues dans l'image (mots, références de pool).
