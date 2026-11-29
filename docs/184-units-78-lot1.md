# Phase 81, lot 1 : suites de TObjWarpBoss_8C1E7C88 et TQuestVmDownLoadServer

Spec : `specs/080-units-100/`. Worktree `../wt/p81-1` (branche `phase81-units-1`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra.

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Gardées en `near` | Restent |
| --- | --- | --- | --- | --- | --- |
| `TObjWarpBoss_8C1E7C88` | 255/283 | **263/283** | 8 | 5 nouvelles | 20 |
| `TQuestVmDownLoadServer` | 56/70 | **66/70** | 10 | 0 nouvelle | 4 |

Total : **18 fonctions** prouvées (`@addr`). Aucune unité complétée : les 4 manques de
TQuestVmDownLoadServer sont les impasses `near` connues (docs/179), non reprises (consigne).

Fichiers modifiés : `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`,
`tests/mwshc/units/TQuestVmDownLoadServer.cpp`, `docs/45-codegen-patterns.md` (P8.1340 à P8.1350).
Fichier créé : ce document. `symbols/proofs.csv` non modifié (consigne).

## TQuestVmDownLoadServer (10)

Les dix fonctions jamais tentées sont prouvées :

- `TAdRicoRingCtrl` : constructeur 8C22CA04 (`this` en pile, P3.5 : il appelle
  `set_part_positions`), `render` 8C22CB5C (statiques locales gardées, P8.1342 ; couleur hissée,
  P8.1343).
- Réception VM : `vm_quest_file_open_received` 8C22D3E4 (commande `VmQuestOpenCmd`,
  `strtok(name, ".")` puis `strtok(0, "")`), `vm_quest_file_chunk_received` 8C22D620
  (`dst += block * 0x400;` avant `memcpy`, P8.1340 ; `switch (vm_quest_with_dat)`).
- Serveur : `run_task` 8C22DBDC (table de 22 cas ; blocs dans l'ordre 0..0x10, 0x13, 0x14, 0x11,
  0x12, 0x15), `check_selected_drive` 8C22E230, `choose_file_names` 8C22E45C (`sprintf "%s%02d"`),
  `write_first_file` 8C22E558, `write_second_file` 8C22E760, `save_data_file` 8C22E990 (en-tête
  `BackupFileHeader`, `switch` à un seul cas, P8.1341).
- Pool de chaînes : `TQuestVmDownLoadServer_name` est maintenant défini dans le fichier
  (`"TQuestVmDownLoadServer"`) ; avec les littéraux de 8C22D3E4 (".", "", "dat", "bin", "pvr"), le
  pool reproduit 8C343EEC et `// @sym 8C343EEC @stringBase0` est vérifié (`"%s%02d"` à +0x26).
- `VmQuestFile` : en-tête lu comme `name[16]` et `desc[0x24]` (au lieu de 13 mots).
- Les bornes de `choose_file_names` sont deux globales séparées (8C2ECE88, 8C2ECE8C) : l'image
  lit la seconde par son propre littéral.

Restent (impasses connues, docs/179) : 8C22C74C, 8C22CD70, 8C22CE04, 8C22D9CC. Le constructeur
8C22CA04 suit P3.5 sans écart : il pourrait aider à reprendre 8C22C74C (même forme).

## TObjWarpBoss_8C1E7C88 (8)

- TObjWarpBoss : constructeur 8C1E7DF8 (`switch` d'aire avec `case 0` écrit après les autres,
  taille 0x1B0 : bourrage ajouté en fin de classe), `v09` 8C1E8218 (`editor_apply_params` de
  functions.csv ; slot 9 de la vtable 8C283484), `update_menu` 8C1E8890 (forme directe,
  `case -1` en dernier, `case 5` vide).
- Les données de l'unité sont écrites dans l'ordre de l'image : listes de fichiers, descripteurs
  BML 8C337B80 et 8C337BAC (`BmlFiles`), `TObjWarpBoss_name`. Le pool 8C337BC8 est alors exact :
  les chaînes de `v09` tombent à +0xE9 et +0xFB (P8.534 confirmé) ; `@stringBase0` vérifié.
- Joueur : `player_cast_technique_and_send_6x47` 8C1EC764 (deux messages 6x8D et 6x47, P8.1346 à
  P8.1348), `player_phase_technique_enter` 8C1ECAC0, `player_phase_photon_blast_start_and_send`
  8C1ED718, `player_phase_photon_blast_enter` 8C1EDAD8 (P8.1344, P8.1345),
  `player_phase_photon_blast_update` 8C1EDC54 (P8.1349).
- Champs ajoutés (décalages vus dans le code) : TObjPlayer `f_3BD`, `f_3C8`, `f_3D0` (flottant),
  `f_404[19]`, `f_6C4` (`PbAim` : cible +4 et accesseur `get_target()`, deux additions comme
  P8.1202) ; `Sub418` : `kind` +0, `timer` +8, `speed` +0xC, `targets[10]` +0x14, accesseur
  `slot(i)` ; TObjAreaWarp `f_88`, `f_DC`, `window_EC`. Structures : `TechState` (cible +0x20),
  `IdPair` (cibles signées), `IdEntryB` (constructeur 8C01EF40, distinct de `IdEntry` 8C01EF30),
  `TBinModel` (modèles +0x42C, motions +0x430).

## Impasses (formes essayées)

| Adresse | Fonction | Écart | Formes essayées |
| --- | --- | --- | --- |
| 8C1E7C88 | `TObjWarpBoss_load_assets` | modèle en r13 au lieu de r14 (58 octets) | locale unique pour les deux branches ; `permute.py` 58 → 42 octets |
| 8C1EC938 | `sub6x47_handler` | registres r11/r12/r13 permutés (commande, indice, niveau ; 48 octets) | prédicats inline `long r = 0; if (…) r = 1;` (validés), `!id_is_remote`, `long n` ; déclarations en tête dans quatre ordres, paramètre typé ; `permute.py` 48 → 33 octets |
| 8C1ECC64 | `player_phase_technique_update` | `player_get_stand_motion` déroulé : type en r5, 0xF0 hissé en r4 (55 octets), même écart que 8C1EC268 | corps écrit en clair, locale `short`, ligne de table en locale, cast ; `permute.py` sans gain |
| 8C1ED4DC | `sub6x33_handler` | `mov #0,r1 ; mov r1,r0` pour `active = 0` (32 octets) | `void *` converti (corrige le prologue), pointeur de slot, ordre des affectations (4 ordres), locale `long z` ; `permute.py` 32 → 22 octets (`(char)` sans sens) |
| 8C1EAADC | `player_phase_attack1_local_update` | essai borné de P8.1202 : toujours `mov.l @(12,r4)` | `Attack *a = &p->attack;` puis `a->get_flags()` direct, en locale, `has()`, pointeur sur `v` : P8.1085 **non levée** ; 8C1EBDB4 non retentée |

Non tentées : 8C1E8328 (`open_menu`, 760 octets, aides de fenêtres répétées), 8C1E8D0C (`shlr ;
shll` de l'impasse 8C1E9090), 8C1EB5B0 (786), 8C1ED190 et 8C1ED880 (chaînes de validation comme
8C1EC938). Impasses `near` antérieures (docs/181, docs/182) non reprises.

## permute.py

| Adresse | Départ | Meilleur | Essais | Résultat |
| --- | --- | --- | --- | --- |
| 8C1ED4DC `sub6x33_handler` | 32 | 22 | 2 299 | `(char)` sur l'identifiant : forme sans sens, rejetée |
| 8C1ECC64 `player_phase_technique_update` | 55 | 55 | 2 821 | aucun gain |
| 8C1E7C88 `TObjWarpBoss_load_assets` | 58 | 42 | 2 346 | `8 <= a` et `models` en temporaire : pas de correspondance |
| 8C1EC938 `sub6x47_handler` | 48 | 33 | 2 051 | `signed char tech`, `idx` déclaré après : reste la permutation r11/r13 |

Chaque appel : `--jobs 2 --max-minutes 3`.

## Points à vérifier par l'agent principal

- `@sym` locaux sans nom dans globals.csv : `vm_quest_file_prefix` (8C2ECE70),
  `quest_download_file_name_end` (8C2ECE8C), `vm_quest_vms_comment` (8C325398),
  `rico_ring_base` (8C2ED058, Vec3 ; globals.csv nomme les flottants `rico_ring_base_x/z`),
  `warp_boss_object_8C4F3C48`, `warp_boss_motion_8C4F3C50`, `player_motion_ids_8C2F2E4E`,
  `player_motion_ids_8C2F2E6C` (rangées 1 et 2 de `player_motion_ids_b`), `__ct__8IdEntryBFv`
  (8C01EF40, `entity_id_pair_ctor_b`), `warp_boss_bml_8C337B80/8C337BAC` (descripteurs BML).
- `quest_vm_download_drive_const` (8C343ED4) est un `Vec2` {265 251} (globals.csv : `f32`).
  `quest_download_file_name_table` (8C2ECE88) est un `long` (globals.csv : `f32[15]`).
- 8C1E8218 est prouvée sous le nom C++ `v09__12TObjWarpBoss` (slot 9) ; functions.csv la nomme
  `TObjWarpBoss_editor_apply_params`.
- Signatures vues par le code : `photon_blast_start(long, long)` (`extu.w` du second),
  `player_collect_technique_targets(long, TObjPlayer *)`, `photon_blast_get_selected_type` rend
  un `short` ; `vm_quest_drive_select_get_cursor` rend un `signed char` ;
  `buMakeBackupFileImage` rend la taille en blocs ou 0xFFFFFF00.
- Les statiques locales de 8C22CB5C (8C2ED064..8C2ED078, gardes 8C516E24..8C516E2A, sommets
  8C343D8C) sont masquées dans mw_compare (3/20 relocations vérifiées).
- `check_proofs_symbols.py -v` lit `symbols/proofs.csv` (non mis à jour) : les 18 nouvelles
  preuves n'y sont pas encore contrôlées.
- Dumps patchés (quêtes) : aucun nom ni type n'en vient.

## Contrôles

- `tools/mw_compare.py` : TObjWarpBoss 197/197, TQuestVmDownLoadServer 59/59.
- `python3 tools/check_proofs_symbols.py -v` : 13 074 fonctions prouvées, 0 contradiction.
- `tools/run_proofs.sh` complet depuis le worktree : 1 229 fichiers, 0 échec, 0 erreur, 13 109 fonctions recompilées.

## Auto-contrôle (graine 2026)

`random.seed(2026)`, 20 éléments tirés parmi les 18 preuves et les 11 patterns P8.1340 à P8.1350 :
8C22D620, 8C1E7DF8, 8C1EDAD8, P8.1348, P8.1342, P8.1350, 8C22E558, P8.1341, P8.1343, 8C1EDC54,
8C1EC764, P8.1346, 8C1ED718, 8C1ECAC0, P8.1345, 8C22CA04, 8C22E990, 8C22CB5C, 8C1E8218, 8C22DBDC.
Résultat : **20/20**. Les 13 fonctions sont MATCH (mw_compare) et leur nom correspond au rôle de
functions.csv (8C1E8218 : nom de slot `v09`, voir plus haut) ; les 6 patterns prouvés citent des
adresses MATCH ; P8.1350 cite trois lignes `// near` présentes dans le fichier.

## Usage

Environ 240 appels d'outils ; quatre lancements de permute.py (3 minutes chacun). Brouillon :
dossier scratch-1 du lot.
