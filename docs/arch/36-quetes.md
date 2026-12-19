# 36 — Quêtes : machine virtuelle, scripts, chargement, drapeaux

Lot 3 de la phase 138 (US3). Sous-document de la vue d'ensemble du jeu (docs/arch/30-jeu.md).
Rédigé le 2026-12-11. Lecture seule : rien dans `symbols/`, `tests/`, `build/` n'a changé.

Niveaux de certitude employés : **prouvé** (source identique à l'octet dans `tests/mwshc/`),
**analyse certaine** (lu dans le code ou dans une table de l'image, sans doute), **probable**,
**hypothèse**. Toutes les adresses sont en mémoire (1ST_READ chargé en 8C010000 ; décalage dans
`build/baserom.bin` = adresse − 0x8C000000).

Domaine sensible : les quêtes font partie des domaines patchés dans 22 dumps sur 23 (docs/84,
`ExitAnywhere` remet `is_in_quest` et `dat_source_type` à zéro). Rien ici ne vient des valeurs des
dumps. Tout vient des preuves, de `build/src/` et de la table d'opcodes lue dans l'image.

## 1. Rôle

Le jeu exécute des scripts de quête compilés (fichiers `.bin`). Une petite machine virtuelle les
interprète :
- un octet d'opcode (préfixe 0xF8 pour la deuxième page), puis des arguments **en ligne** dans le
  code (octets, mots de 16 bits, longs de 32 bits, chaînes) ; il n'y a pas de pile d'arguments ;
- 256 registres de 32 bits, une table de labels, une pile de retour de 16 entrées ;
- plusieurs **fils** (`TQuestThread`, tâches `TObject`) qui partagent les registres d'un même script
  mais ont chacun leur pc et leur pile ; un fil s'exécute jusqu'à ce qu'un opcode « rende la main »
  (fin de trame, attente d'un message, d'un menu, d'un fondu) ;
- 369 opcodes servis par une table de 512 paires {décodeur, gestionnaire}.

Les mêmes mécanismes servent aux scripts de zone hors quête (ville, forêt… : fichiers
`map_*_j.bin`, emplacement 1), aux déclencheurs posés sur la carte (sphères, PNJ, panneaux, capteurs
de chat), au tableau de quêtes et aux fils « succès / échec / abandon / sortie ».

Un second interpréteur, beaucoup plus petit, joue les scripts d'événements de set (vagues d'ennemis,
interrupteurs) : § 12.

Frontières :
- téléchargement des quêtes en ligne (commandes A6/A7, 44/13, morceaux) : lot 2,
  [20-reseau.md](20-reseau.md) ; ici seulement l'arrivée dans les tampons ;
- contenu du `.dat` (objets et ennemis posés) : [35-cartes.md](35-cartes.md) et [32-ennemis.md](32-ennemis.md) ;
- fenêtres de message et menus : [37-menus.md](37-menus.md).

## 2. Schéma d'appel

```
Démarrage d'une quête (hors ligne, en ligne, carte mémoire)
  request_quest_start_from_file / _downloaded / _vm      (dat_source_type 1 / 2 ou 4 / 3)
    request_quest_start                                  (drapeau lu par le mode de jeu)
  game_mode_offline_start_quest  ou  game_mode_online_start_quest
    quest_session_reset[_online]       (détruit l'ancien TQuestData, remet les registres de résultat)
    quest_floor_handlers_reset         (18 gestionnaires d'étage à -1)
    quest_script_create                (selon dat_source_type : charge le .bin, TQuestData 0xB8)
      TQuestData_ctor* / en ligne : syMalloc(taille + 0x400), memcpy
      quest_context_init               (pointe code, labels, registres dans l'image)
    new TQuestThread(quest_data, 0) ; run_task() une fois   (label 0 exécuté tout de suite)
    quest_dat_load                     (objets, ennemis, événements du .dat)
    area_dispatch_init ...
    TQuestThread_create_floor_handler  (label du gestionnaire de l'étage courant)

Chaque trame (arbre des tâches, docs/arch/10-moteur.md)
  TQuestThread::run_task  (automate sur +0xA4)
    état 0/1 : quest_thread_execute(&this->st)
                 quest_context_load    (contexte 0x84 octets -> globales 8C4EBF00..)
                 tant que quest_thread_state == 0 :
                   op = quest_fetch_byte() ; si op == 0xF8 : op = 0x100 + quest_fetch_byte()
                   table[op].decode(op)           (8C3235C8 + 8*op)
                     qop_getargs_XX : lit les arguments en ligne,
                     saut de queue vers table[op].handler(args)
                 quest_context_save    (globales -> contexte)
               renvoie l'état (1 trame, 2 fin du fil, 3 fin du parent, 4.. attentes)
    états 4..11 : attentes (bulle de texte, bouton, menu, fondu, saisie)

Déclencheurs qui créent un fil (label = entrée de la table des labels)
  TObjQuestCol*::on_trigger, TOQuestTriggerBase::run_task, TObjNpcBase_update_talk,
  TObjMesBase_on_player_action, TOAttackableCol_on_hit, TOChatSensor_check_message,
  TWindowSubQuestBoard (tableau), guichet (registres succès/échec/abandon), sortie (registre exit)
```

## 3. Fonctions clés

### 3.1 Interpréteur

| Adresse et nom | | Rôle | Niveau, preuve |
|---|---|---|---|
| 8C16C328 `quest_context_init` | | Remplit un contexte depuis l'en-tête de l'image : code = img + img[0], labels = img + img[1], registres = img + img[2] ; met à zéro pc, profondeur, fenêtres, les 0x400 octets de registres et la pile. | prouvé, `tests/mwshc/units/unit_8C16C328.cpp` |
| 8C16C3AC `quest_context_load` | | Recopie un contexte (0x84 octets) dans les globales 8C4EBF00… | prouvé, idem |
| 8C16C4B4 `quest_context_save` | | Inverse ; remet à 0 les globales des fenêtres après copie. | prouvé, idem |
| 8C16C5C0 `quest_close_windows` | | Ferme les fenêtres de message, de liste, du tableau, et les trois fenêtres de remise d'objet. | prouvé, idem |
| 8C16C658 `quest_thread_execute` | | Boucle d'exécution d'un fil (voir § 2). Rend `quest_thread_state`. | prouvé, idem |
| 8C16C6D4 `quest_fetch_byte` | | `quest_bytecode[quest_pc++]`. Seul appelant : l'exécuteur. | prouvé, `tests/mwshc/units/quest_fetch_byte.cpp` |
| 8C16C6F0 `qop_getargs_unnamed` … 8C16CDDC `qop_getargs_WB_1` | | 19 décodeurs d'arguments (§ 5). | prouvé, `tests/mwshc/units/quest_opcodes.cpp` |
| 8C16CE34 `qop_00_nop` … 8C172924 `qop_F8BB_write_flag_buf_to_event_flags2` | | 369 gestionnaires (§ 14). Les 369 sont listés dans `symbols/proofs.csv`. | prouvé, `tests/mwshc/units/quest_opcodes.cpp` et `tests/mwshc/families_p12.cpp` |
| 8C172F40 `quest_text_expand_tags` | | Copie une chaîne du script en développant les balises `<…>` (§ 11). | prouvé, `tests/mwshc/units/quest_opcodes.cpp` |
| 8C172D80 `quest_text_expand_tag` | | Développe une balise : `<rNN>`, `color N`, ou l'une des 12 balises nommées. | prouvé, idem |

L'unité `quest_opcodes` couvre 8C16C6F0–8C172F40 et est prouvée entière (`@unit quest_opcodes`,
`build/src/game/units/quest_opcodes.c`, en-tête). Le fichier réel est
`build/src/game/units/quest_opcodes.c` (la règle de placement cite `game/modules/`, mais
`gen_sources.py` a rangé l'unité dans `game/units/`).

### 3.2 Fils, données de quête, tableau

| Adresse et nom | | Rôle | Niveau, preuve |
|---|---|---|---|
| 8C173050 `TQuestData_ctor` | | Charge un `.bin` depuis le GD (dossier `quest_strings` + 0), alloue taille + 0x400, contexte. | prouvé, `tests/mwshc/units/TQuestThread.cpp` |
| 8C173104 `TQuestData_ctor2` | | Variante avec emplacement : 0 = quête (crée aussi le fil du label 0), 1 = script de zone (`quest_data_slot1`). | prouvé, idem |
| 8C173260 `TQuestData_ctor3` | | Variante emplacement + source (0 GD, 1 fichier hôte de débogage). | prouvé, idem |
| 8C173400 `quest_script_create` | | Selon `dat_source_type` : 1 fichier `quest_file_name` ; 2 et 4 tampon `quest_online_bin` ; 3 tampon `quest_vm_buffer` ; 0 rien. | analyse certaine (`build/src/game/units/TQuestThread.c`) ; déclaré dans `tests/mwshc/units/game_mode_online.cpp` |
| 8C173658 `quest_data_create_for_area` | | Script de zone : choisit `map_*` selon la zone et la langue, Ultimate à part, `TQuestData_ctor2(…, 1)`. | prouvé, `tests/mwshc/units/TQuestThread.cpp` |
| 8C173798 `quest_data_destroy_for_area` | | Marque `quest_data_slot1` à détruire. | prouvé, idem |
| 8C17383C `quest_get_register` | | `q->st.regs[i]` (0 si q nul). Utilisé par le guichet (0xFF, 0xFD), les PNJ, `TOBind`, le tableau (0x4A+i). | prouvé, idem |
| 8C173850 `quest_set_register` | | Écrit un registre d'un `TQuestData`. | prouvé, idem |
| 8C17389C `sub6x77_handler` | | Sous-commande 6x77 reçue : `quest_data->regs[reg] = value` si reg ≤ 0xFF. | prouvé, idem |
| 8C1738E4 `quest_floor_handlers_reset` | | 18 gestionnaires d'étage à -1. | prouvé, idem |
| 8C173924 `quest_set_floor_handler` | | `quest_floor_handlers[i] = label` ; boucle infinie si i > 17. | prouvé, idem |
| 8C173954 `TQuestThread_ctor` | | Copie le contexte du `TQuestData` (0x84 octets), pc = labels[label] ; boucle infinie si le label vaut -1. Taille 0xA8. | prouvé, idem |
| 8C1739D4 `TQuestThread_create` | | `new TQuestThread(quest_data, label)` si `quest_data`. | prouvé, idem |
| 8C173A88 `TQuestThread_create_stage` | | Idem, puis rattache le fil à `tl_00`. | prouvé, idem |
| 8C173B54 `TQuestThread_create_floor_handler` | | Fil du label `quest_floor_handlers[current_floor]` s'il n'est pas -1. | prouvé, idem |
| 8C173C68 `TQuestThread_run_task` | | Automate du fil (§ 6). | prouvé, idem |
| 8C173EAC `quest_destroy_threads` | | Parcourt l'arbre et marque à détruire chaque tâche nommée `TQuestThread`. | prouvé, idem |
| 8C173F24 `TQuestThreadBoard_ctor` | | Fil du tableau de quêtes (une seule instance, `quest_thread_board`). | prouvé, idem |
| 8C174030 `TQuestThreadBoard_run_task` | | Même automate ; ferme aussi le tableau sur le bouton 8 ou si le menu principal se ferme. | prouvé, idem |
| 8C1742D4 `TQuestThreadBoard_create` | | Créé par 8C21E964 `TWindowSubQuestBoard_run_task` avec le label de l'entrée choisie. | prouvé, idem |

### 3.3 Chargement et session

| Adresse et nom | | Rôle | Niveau, preuve |
|---|---|---|---|
| 8C1A7530 `quest_set_file_names` | | `quest_file_name` = nom + `_j.bin`/`_e.bin`/… selon `language` ; `quest_dat_file_name` = nom + `_j.dat`. | prouvé, `tests/mwshc/units/str_j_bin.cpp` |
| 8C159CA0 `request_quest_start_no_dat` | | `is_in_quest = 0`, `dat_source_type = 0`, `request_quest_start`. Copie en 8C2091B4 `request_quest_start_no_dat_8C2091B4`. | prouvé, `tests/mwshc/units/THunterGuildSeqOffline.cpp`, `tests/mwshc/units/request_quest_start_no_dat_8C2091B4.cpp` |
| 8C159CBC `request_quest_start_from_file` | | `is_in_quest = 1`, source 1 (disque). | prouvé, `tests/mwshc/units/THunterGuildSeqOffline.cpp` |
| 8C209194 `request_quest_start_downloaded` | | `is_in_quest = 1`, source 2 (téléchargée). | prouvé, `tests/mwshc/units/THunterGuildSeqOnline_Server.cpp` |
| 8C22369C `request_quest_start_vm` | | `is_in_quest = 1`, source 3 (carte mémoire). | prouvé, `tests/mwshc/units/TQuestListVM.cpp` |
| 8C208490 `quest_file_chunk_received` | | Fin du téléchargement : décompresse `.bin` et `.dat`, source 2 (4 en mode défi), `request_quest_start`. | analyse certaine, `build/src/game/units/unit_8C207F98.c` (lot 2 pour le reste) |
| 8C01C21C `request_quest_start` | | Pose la demande lue par la boucle du mode de jeu. | probable (`build/src/game/units/str_Date_01_08_28_10_56_Revi.c`) |
| 8C0E8134 `game_mode_offline_start_quest` | | Séquence de démarrage hors ligne (§ 2). | prouvé, `tests/mwshc/units/str_TFileLoading.cpp` |
| 8C11585C `game_mode_online_start_quest` | | Même séquence en ligne. | analyse certaine, `build/src/game/units/str_map_visuallobby.c` |
| 8C0E84AC `quest_session_reset` | | Détruit `quest_data`, remet les quatre registres de résultat, `is_in_quest = 0`, portes, warps. | prouvé, `tests/mwshc/units/str_TFileLoading.cpp` |
| 8C1500E8 `quest_dat_load` | | `.dat` selon `dat_source_type` (1 fichier, 2/3 tampons, 4 tampon par 8C1504BC `quest_dat_load_from_buffer`). | prouvé, `tests/mwshc/units/str_SET.cpp` |
| 8C1501D4 `quest_dat_load_floor_sets` | | Pour 18 étages : blocs 1 (objets, 0x44 o.), 2 (ennemis, 0x48 o.), 3 (événements). | prouvé, idem |
| 8C159578 `quest_failure_registers_reset` | | Les quatre registres de résultat à -1. | prouvé, `tests/mwshc/units/THunterGuildSeqOffline.cpp` |
| 8C1595B8 `quest_run_exit_thread` | | Si `quest_exit_register` ≠ -1 : fil de sortie, exécuté une fois tout de suite (vtable mot 3). | prouvé, idem |
| 8C159840 `THunterGuildSeqOffline_report_quest_result` | | Guichet : registre 0xFF = 1 → succès (message 0xB, fil `quest_success_register`) ; sinon registre 0xFD = 1 → échec (fil `quest_failure_register`). | prouvé, idem |

### 3.4 Carte mémoire (quêtes « VM »)

| Adresse et nom | | Rôle | Niveau |
|---|---|---|---|
| 8C2223D8 `TQuestListVM_ctor` | | Liste hors ligne des quêtes stockées sur la carte mémoire. | prouvé, `tests/mwshc/units/TQuestListVM.cpp` |
| 8C2227C0 `TQuestListVM_reserve_buffer` | | `quest_vm_buffer` = tampon de 0x40000 octets. | prouvé, idem |
| 8C222A30 `TQuestListVM_parse_loaded_file` | | `buAnalyzeBackupFileImage`, 8C22D8C0 `vm_quest_file_decrypt`, 8C22D9CC `vm_quest_file_check_crc`, 8C10567C `psov2_decrypt_prs_decompress`, puis contrôle d'en-tête. | prouvé, idem |
| 8C222BBC `TQuestListVM_accept_quest_header` | | Refuse si langue (+0x10) ou numéro (+0x12) vaut -1 ; accepte la langue du jeu et un type (+0x11) 0 ou 2 ; pas de doublon de titre. | prouvé, idem |
| 8C22366C `quest_vm_release_buffer` | | Libère le tampon après `quest_dat_load`. | prouvé, idem |
| 8C23A67C `TAdQuestVM_run_task` | | Écran de choix du lecteur de carte mémoire. | prouvé, `tests/mwshc/units/TAdQuestVM.cpp` |
| 8C22DBDC `TQuestVmDownLoadServer_run_task` | | Téléchargement en ligne d'une quête vers la carte mémoire (chiffrement 8C22D7DC `vm_quest_file_encrypt`). Réseau : lot 2. | prouvé, `tests/mwshc/units/TQuestVmDownLoadServer.cpp` |
| 8C1C7778 `TAdLoadQuest_ctor` | | Animation de chargement (quatre émetteurs de particules) ; aucun rôle dans le script. | prouvé, `tests/mwshc/units/TAdLoadQuest.cpp` |

### 3.5 Drapeaux

| Adresse et nom | | Rôle | Niveau |
|---|---|---|---|
| 8C177AF8 `quest_flags_load_from_char_file` | | `quest_flags` ← `char_file_part2` + 0x44 (0x200 octets). | prouvé, `tests/mwshc/units/quest.cpp` |
| 8C177B24 `quest_flag_set_or_send` | | En séquence 16 (en ligne) : 8C1A7614 `send_quest_flag_6x75` ; sinon 8C177B58 `quest_flag_set`. | prouvé, idem |
| 8C177CB0 `quest_flag_clear` | | Efface un drapeau (difficulté courante). | prouvé, idem |
| 8C177D48 `quest_flag_get` | | Lit un drapeau ; -1 si hors bornes. | prouvé, idem |
| 8C177E6C `quest_flags_save_to_char_file` | | Hors ligne seulement ; lance d'abord le fil de sortie si `is_in_quest`. | prouvé, idem |
| 8C1A75E4 `sub6x75_handler` | | 6x75 reçu : action 0 pose, 1 efface. | prouvé, `tests/mwshc/units/subcommand_handlers_8C1A75E4.cpp` |

## 4. Globales et structures

### 4.1 Globales de la machine (bloc 8C4EBF00–8C4EBFE7)

Toutes chargées et sauvées par `quest_context_load` / `quest_context_save` : elles ne valent que
pendant `quest_thread_execute`. Hors de cet appel, elles gardent le dernier fil exécuté
(analyse certaine, `tests/mwshc/units/unit_8C16C328.cpp`).

| Adresse et nom | | Type | Contexte | Rôle |
|---|---|---|---|---|
| 8C4EBF00 `quest_bytecode` | | u8 * | +0x00 | Début du code (img + img[0]). |
| 8C4EBF04 `quest_label_offsets` | | u32 * | +0x04 | Table des labels : décalage dans le code, -1 si absent. |
| 8C4EBF08 `quest_registers` | | s32 * | +0x08 | 256 registres (0x400 octets), **partagés** par les fils d'un même `TQuestData`. |
| 8C4EBF0C `quest_message_window` | | fenêtre | +0x0C | Fenêtre de `qop_5A_window_msg`. |
| 8C4EBF10 `quest_msg_qb_window` | | fenêtre | (aucun) | Fenêtre de `qop_D6_disp_msg_qb` ; pas dans le contexte. |
| 8C4EBF14 `quest_list_window` | | fenêtre | +0x10 | Menu de `qop_51_list`. |
| 8C4EBF18 `quest_list_result_register` | | u8 | +0x14 | Registre qui reçoit le choix du menu. |
| 8C4EBF1C `quest_call_depth` | | s32 | +0x1C | Profondeur de pile (0..16, sans contrôle). |
| 8C4EBF20 `quest_pc` | | s32 | +0x20 | Position dans le code. |
| 8C4EBF24 `quest_8C4EBF24` | | s32 | +0x24 | Inconnu (copié seulement). |
| 8C4EBF28 `quest_thread_state` | | s32 | (aucun) | 0 = continuer ; ≠ 0 = rendre la main (§ 6). |
| 8C4EBF2C `quest_8C4EBF2C` | | s32 | +0x28 | Inconnu (copié seulement). |
| 8C4EBF30 `quest_message_speaker` | | s32 | +0x2C | Locuteur du dernier `qop_50_message`. |
| 8C4EBF34 `quest_call_stack` | | u32[16] | +0x30..+0x6F | Adresses de retour (valeurs de pc). |
| 8C4EBFC0 `quest_context_saved_70` | | u8 | +0x70 | Octet sauvé (rôle inconnu) ; aussi +0x71, +0x72, +0x74. |
| 8C4EBFC8 `quest_award_item_name_window` | | objet | +0x78 | Saisie du nom (état 9). |
| 8C4EBFCC `quest_award_item_select_window` | | objet | +0x7C | Choix d'un nom (état 10). |
| 8C4EBFD0 `quest_award_item_ok_window` | | objet | +0x80 | Confirmation (état 11). |
| 8C4EBFE0 `quest_text_tag_cursor` | | char * | — | Curseur de lecture des balises. |
| 8C4EBFE4 `text_tag_out` | | char * | — | Curseur d'écriture des balises. |

### 4.2 Autres globales

| Adresse et nom | | Rôle | Source |
|---|---|---|---|
| 8C4EC020 `quest_data` | | `TQuestData` de la quête (emplacement 0). | `symbols/globals.csv`, preuve `tests/mwshc/units/TQuestThread.cpp` |
| 8C4EC024 `quest_data_slot1` | | `TQuestData` du script de zone (emplacement 1). | idem |
| 8C4EC028 `quest_board_entries` | | 6 × 0x24 : texte (0x20) + label (+0x20) du tableau de quêtes. | idem |
| 8C4EC100 `quest_floor_handlers` | | s32[18] : label par étage, -1 si aucun. | idem |
| 8C4EC148 `quest_thread_board` | | Instance unique de `TQuestThreadBoard`. | idem |
| 8C4EB5E0 `quest_failure_register` | | Label du fil d'échec (-1 sinon). | `symbols/globals.csv` |
| 8C4EB5E4 `quest_success_register` | | Label du fil de succès. | idem |
| 8C4EB5E8 `quest_cancel_register` | | Label du fil d'abandon (guichet en ligne). | idem |
| 8C4EB5EC `quest_exit_register` | | Label du fil de sortie. | idem |
| 8C4EC1E0 `quest_flags` | | u8[4][0x80] : 1024 drapeaux par difficulté. | preuve `tests/mwshc/units/quest.cpp` |
| 8C4EC4E8 `guild_card_file` | | Fichier des cartes de guilde ; drapeaux d'événement (256 octets) en +0x3214. | preuve `tests/mwshc/units/quest_opcodes.cpp` |
| 8C4ED300 `is_in_quest` | | 1 pendant une quête. | `symbols/globals.csv` (provenance newserv) |
| 8C4ED304 `quest_file_name` | | Nom du `.bin` (32 octets). | idem |
| 8C4ED324 `quest_dat_file_name` | | Nom du `.dat`. | idem |
| 8C4ED344 `dat_source_type` | | 0 aucune, 1 disque, 2 téléchargée, 3 carte mémoire, 4 téléchargée en mode défi. | analyse certaine (écrivains cités en § 3.3) |
| 8C516468 `quest_online_bin` | | `.bin` décompressé (en ligne). | `symbols/globals.csv` |
| 8C51646C `quest_online_dat` | | `.dat` décompressé (en ligne). | idem |
| 8C516B60 `quest_vm_buffer` | | Tampon de quête carte mémoire (0x40000). | idem |
| 8C4ECFD4 `quest_col_root` | | Parent des sphères de déclenchement créées par les opcodes 8C/8D/8E/8F/97. | idem |

Tables de données :
- 8C3235C8 : table des opcodes, 512 × {décodeur, gestionnaire} (8 octets), jusqu'à 8C3245C8.
  Nommée `quest_opcodes` dans la preuve ; absente de `symbols/globals.csv`. Zone `game_data`
  (8C28FB30–8C34D000, `rw-`, `symbols/memory-map.csv`). Analyse certaine (lue dans l'image).
- 8C3245C8 : 12 paires {nom de balise, fonction} pour `quest_text_expand_tag` (« hero name »,
  « hero job », « time », « award item »…). Analyse certaine.
- 8C291A88 `qop_54_se_ids` : 25 identifiants de sons pour `qop_54_se`.
- 8C323560 : noms des musiques de `qop_55_bgm` (`quest_bgm_names` dans la preuve).
- 8C324710 et 8C324788 : noms des scripts de zone (`map_city_off_j.bin`…), 6 par langue, normal et
  Ultimate (`quest_area_files`, `quest_area_files_ult` dans la preuve).

### 4.3 En-tête du fichier `.bin`

Lu par le code (analyse certaine) :

| Décalage | Taille | Rôle | Lecteur |
|---|---|---|---|
| +0x00 | 4 | Décalage du code | `quest_context_init` |
| +0x04 | 4 | Décalage de la table des labels (u32 par label) | idem |
| +0x08 | 4 | Décalage des registres : la fin du fichier ; les 0x400 octets ajoutés à l'allocation les reçoivent | idem (memset 0x400) |
| +0x10 | 1 | Langue (-1 refusé) | `TQuestListVM_accept_quest_header` |
| +0x11 | 1 | Type (0 ou 2 acceptés pour une quête carte mémoire) | idem |
| +0x12 | 2 | Numéro de quête (-1 refusé) | idem |
| +0x14 | 0x20 | Titre | 8C173878 `quest_get_title`, liste VM |
| +0x34 | 0x80 | Description courte | liste VM |

Tous les chargeurs allouent `taille + 0x400` puis copient l'image : les registres vivent donc dans
ce surplus, juste après le fichier, si +0x08 vaut la taille du fichier. C'est cohérent avec le format
connu de newserv (troisième champ = taille), fait seulement.

### 4.4 Contexte de fil (0x84 octets)

Défini par la preuve `tests/mwshc/units/unit_8C16C328.cpp` (`QuestContext`) et
`tests/mwshc/units/TQuestThread.cpp` (`QuestThreadState`). Prouvé.

| Contexte | Rôle |
|---|---|
| +0x00 | code |
| +0x04 | labels |
| +0x08 | registres |
| +0x0C | fenêtre de message |
| +0x10 | menu (`qop_51_list`), testé par l'état 7 |
| +0x14 | registre du choix (u8) |
| +0x1C | profondeur de pile |
| +0x20 | pc |
| +0x24, +0x28, +0x2C | 8C4EBF24, 8C4EBF2C, locuteur |
| +0x30..+0x6F | pile (16 × u32) |
| +0x70..+0x75 | octets et mots sauvés (rôle inconnu) |
| +0x78, +0x7C, +0x80 | fenêtres de remise d'objet (états 9, 10, 11) |

### 4.5 Objets

| Classe | Vtable | Taille | Champs (prouvés) |
|---|---|---|---|
| `TQuestData` | vtable 8C27B798 | 0xB8 | +0x28 contexte (registres en +0x30), +0xAC image du `.bin`, +0xB4 emplacement (0 quête, 1 zone) |
| `TQuestThread` | vtable 8C27B77C | 0xA8 | +0x20 contexte (code +0x20, labels +0x24, registres +0x28, menu +0x30, registre de choix +0x34, pc +0x40), +0xA4 état de l'automate |
| `TQuestThreadBoard` | vtable 8C27B760 | 0xA8 | +0x20 contexte, +0x2C et +0x30 fenêtres du tableau (recouvrent le contexte), +0xA4 état |
| `TObjQuestColBase` | vtable 8C27E130 | 0xF4 | +0xE4 rayon, +0xE8 label (`event_no`), +0xEC joueur dehors, +0xF0 fil lancé (`symbols/class-fields.csv`) |
| `TOQuestTriggerBase` | vtable 8C273A2C | — | +0x110 label, +0x114 fil (`symbols/class-fields.csv`) |

Les trois premières classes héritent de `TObject` (vtables, `build/src/game/units/TQuestThread.c`).
Mot 3 de la vtable de `TQuestThread` = 8C173C68 `TQuestThread_run_task` : les mots 0 et 1 sont nuls,
la méthode n est au mot n + 2 (lu dans l'image).

## 5. Décodeurs d'arguments

Chaque décodeur reçoit l'index d'opcode dans r4, lit ses arguments à `quest_bytecode + quest_pc`,
avance `quest_pc`, puis **saute** (jmp, saut de queue) au gestionnaire de la même entrée avec les
arguments dans r4..r7. Les longs et mots sont lus par memcpy (pas d'alignement exigé). Un octet B
arrive signe-étendu (mov.b) ; les gestionnaires prouvés le traitent en `unsigned char` (extu.b).
Prouvé (`tests/mwshc/units/quest_opcodes.cpp`) ; désassemblage relu en 8C16C704.

| Adresse et nom | | Format | Gestionnaire reçoit | Entrées |
|---|---|---|---|---:|
| 8C16C6F0 `qop_getargs_unnamed` | | aucun | () | 83 |
| 8C16C704 `qop_getargs_B` | | B | (b) | 82 |
| 8C16C730 `qop_getargs_BB` | | B B | (b, b) | 43 |
| 8C16C770 `qop_getargs_BL` | | B L | (b, l) | 9 |
| 8C16C7C8 `qop_getargs_L` | | L | (l) | 66 |
| 8C16C810 `qop_getargs_LL` | | L L | (l, l) | 27 |
| 8C16C878 `qop_getargs_LLS` | | L L S | (l, l, tampon de 512) | 2 |
| 8C16C928 `qop_getargs_LB` | | L B | (l, b) | 4 |
| 8C16C97C `qop_getargs_W` | | W | (w) | 9 |
| 8C16C9C8 `qop_getargs_BW` | | B W | (b, w) | 1 |
| 8C16CA24 `qop_getargs_BBW` | | B B W | (b, b, w) | 10 |
| 8C16CA90 `qop_getargs_BLW` | | B L W | (b, l, w) | 10 |
| 8C16CB0C `qop_getargs_WB` | | W, n (u8), n × B | (w, n, liste d'octets ; tampon de 18) | 2 |
| 8C16CB8C `qop_getargs_BW_1` | | B, n (u8), n × W | (b, n, liste de mots ; tampon de 17) | 2 |
| 8C16CC20 `qop_getargs_S` | | S | (tampon de 1024) | 6 |
| 8C16CC88 `qop_getargs_LS` | | L S | (l, tampon de 1024) | 5 |
| 8C16CD18 `qop_getargs_BS` | | B S | (b, tampon de 1024) | 3 |
| 8C16CD90 `qop_getargs_W_1` | | W | (w) — même corps que `qop_getargs_W` | 3 |
| 8C16CDDC `qop_getargs_WB_1` | | W B | (w, b) | 2 |

S : chaîne terminée par un zéro, développée par `quest_text_expand_tags` dans un tampon de pile ;
`quest_pc` avance de strlen + 1 de la chaîne **source**. Total : 369 entrées remplies.

Convention « bloc de registres » : beaucoup de gestionnaires à un argument B lisent
R[r], R[r+1]… R[r+4] (index sur 8 bits, `& 0xFF`). Exemples : 8C16EA8C `qop_8C_at_coords_call`
(x, y, z, rayon, label), 8C16F444 `qop_B3_item_create` (trois mots d'objet), 8C1701A4
`qop_F80A_get_coord_of_player`. Liste relevée dans `build/src/game/units/quest_opcodes.c` : 76, 88,
8A, 8B, 8C, 8D, 8E, 8F, 94, 97, B3–B7, C4, D1, DE, EC, F801, F80A, F80D, F825, F82E, F83A, F83B,
F848–F851, F868, F86A, F87A, F87B, F880, F883, F89A, F8A5–F8A7, F8AB.

## 6. États d'un fil

`quest_thread_execute` rend `quest_thread_state` ; `TQuestThread_run_task` le range en +0xA4 et
agit selon sa valeur à la trame suivante (prouvé, `tests/mwshc/units/TQuestThread.cpp`).

| État | Posé par | Effet dans `run_task` |
|---|---|---|
| 0, 1 | 8C16CE74 `qop_02_sync` (1) | Reprend l'exécution à la trame suivante. |
| 2 | 8C16CE38 `qop_01_ret` à profondeur 0 | Le fil se marque à détruire. |
| 3 | 8C16CE68 `qop_03_exit` | Marque à détruire le **parent** (le `TQuestData`, ou `tl_00` pour un fil « stage »). |
| 4 | 8C16D6E8 `qop_50_message`, `qop_5A_window_msg`, `qop_5B_add_msg` | Attend le bouton 4 ; ferme la bulle si le texte est fini, sinon reprend. |
| 5 | `qop_5B_add_msg`, `qop_D6_disp_msg_qb` | Bouton 4 : reprend ; bouton 8 : ferme les fenêtres et termine. |
| 6 | (aucun opcode) | Gelé. |
| 7 | 8C16D7F4 `qop_51_list` | Quand le menu est validé : registre ← valeur choisie, reprend. |
| 8 | 8C16D948 `qop_52_fadein`, 8C16D964 `qop_53_fadeout` | Attend la fin du fondu. |
| 9 | `qop_F865_award_item_name` | Saisie d'un nom au clavier. |
| 10 | `qop_F866_award_item_select` | Choix d'un nom ; `award_item_index` ← choix. |
| 11 | 8C17127C `qop_F86C_award_item_ok` | Confirmation ; registre ← valeur. |

Tout autre gestionnaire laisse l'état à 0 : l'exécuteur enchaîne l'opcode suivant **dans la même
trame**. Un script sans `sync` dans une boucle gèle le jeu (pas de quota d'instructions).

## 7. Registres, labels, appels

Prouvé (`tests/mwshc/units/quest_opcodes.cpp`) :
- registres : `let`/`leti` (08, 09), `leta` (0A : R[a] = adresse de R[b]), `set`/`clear`/`rev`
  (10–12), arithmétique 18–25 et E9/EA (modulo), comparaisons signées (32, 33, 36, 37, 3A, 3B, 3E,
  3F) et non signées (30, 31, 34, 35, 38, 39, 3C, 3D) avec saut ;
- `jmp` 8C16D170 `qop_28_jmp` : `quest_pc = quest_label_offsets[label]` ; pas de contrôle de borne ;
- `call` 8C16D1D8 `qop_29_call` : empile `quest_pc`, saute ; `ret` dépile ; `switch_call`
  8C16D690 `qop_41_switch_call` saute à `list[R[r]]` si 0 ≤ R[r] < n ;
- `jmp_on` / `jmp_off` (2A, 2B) : saut si tous les registres de la liste sont non nuls / nuls ;
- `thread` 8C16CE80 `qop_04_thread` : nouveau fil sur un label (parent = `TQuestData`) ;
  `thread_stg` 8C16CE8C `qop_B1_thread_stg` : idem, parent `tl_00`. Il ne survit **pas** au changement
  d'étage, qui vide `tl_00` (8C033878) ; c'est le fil de `thread` qui survit (mesuré, doc 273 de pso-v2-ep2).

Registres réservés (analyse certaine, lecteurs cités) :
- R255 (0xFF) = 1 : quête réussie, lu par le guichet hors ligne, client et serveur et par
  `TWindowMenuInfomation` ;
- R253 (0xFD) = 1 : quête échouée, lu par le guichet ;
- R74..R80 (0x4A + i, i = 0..6) : état des entrées du tableau de quêtes, lu par
  8C21F0A0 `quest_board_get_entry_register` (prouvé, `tests/mwshc/units/TWindowSubQuestBoardSelect.cpp` ;
  rôle exact des valeurs : probable).

Synchronisation des registres en ligne : 8C16FDE8 `qop_D9_sync_register` et 8C16FE0C
`qop_EF_sync_register2` envoient 6x77 par 8C036BEC `send_subcommand` ; 8C16FE40
`qop_F0_send_regwork` passe par 8C036B84 `send_or_dispatch_subcommand` ; la réception écrit dans
`quest_data` (8C17389C `sub6x77_handler`). Détail réseau : [20-reseau.md](20-reseau.md).

## 8. Qui lance un fil

| Source | Adresse | Label lu | Données | Niveau |
|---|---|---|---|---|
| Démarrage de quête | 8C0E8134 `game_mode_offline_start_quest` | 0 | `quest_data` | prouvé |
| Changement d'étage | 8C173B54 `TQuestThread_create_floor_handler` | `quest_floor_handlers[étage]` (opcodes 95/96) | `quest_data` | prouvé |
| Sphère de quête | 8C19D7B4 `TObjQuestCol_on_trigger` (et A, ALock, Apc, ApcIN, ApcINW) | +0xE8 | `quest_data` ; ferme le tableau | prouvé, `tests/mwshc/units/TObjQuestColBase.cpp` |
| Objet déclencheur | 8C0F15CC `TOQuestTriggerBase_run_task` | +0x110 | `quest_data` si f_010C ∈ [100, 999] et vivant, sinon `quest_data_slot1` | prouvé, `tests/mwshc/units/TOQuestTriggerBase.cpp` |
| Dialogue PNJ | 8C120DA0 `TObjNpcBase_update_talk` | label du PNJ | `quest_data` ou `quest_data_slot1` | prouvé, `tests/mwshc/units/TObjNpcBase.cpp` |
| Panneau de message | 8C1AB790 `TObjMesBase_on_player_action` | label | `quest_data` | prouvé, `tests/mwshc/units/TObjMesBase.cpp` |
| Objet frappé | 8C262E34 `TOAttackableCol_on_hit` | label | les deux | prouvé, `tests/mwshc/units/TOAttackableCol.cpp` |
| Capteur de chat | 8C26911C `TOChatSensor_check_message` | +0x98 | `quest_data` | prouvé, `tests/mwshc/units/TOChatSensor.cpp` |
| Tableau de quêtes | 8C21E964 `TWindowSubQuestBoard_run_task` | `quest_board_entries[i]` + 0x20 (opcode CB) | `TQuestThreadBoard` | prouvé, `tests/mwshc/units/TWindowSubQuestBoard.cpp` |
| Guichet | 8C159840 `THunterGuildSeqOffline_report_quest_result` | registres succès / échec / abandon (A1–A6) | `quest_data` | prouvé |
| Sortie de quête | 8C1595B8 `quest_run_exit_thread` | `quest_exit_register` (BA/BB) | `quest_data` | prouvé |
| Opcodes | `qop_04_thread`, `qop_B1_thread_stg` | argument | `quest_data` | prouvé (`qop_41_switch_call` ne crée pas de fil : il empile pc et saute dans le fil courant) |

Les sphères 8C/8D/8E/8F/97 sont créées par le script lui-même (`qop_8C_at_coords_call` : alloue
0xF4 octets, 8C19D670 `TObjQuestCol_ctor` sous `quest_col_root`, rend l'identifiant dans R[r]).

## 9. Chargement du script

Sources (`dat_source_type`, 8C4ED344) :

| Valeur | Posée par | `.bin` | `.dat` |
|---:|---|---|---|
| 0 | `request_quest_start_no_dat`, 8C0E84AC `quest_session_reset` (indirect), téléchargement raté | aucun | aucun |
| 1 | `request_quest_start_from_file` (guichet hors ligne) | GD : `quest_file_name` | GD : `quest_dat_file_name` |
| 2 | `request_quest_start_downloaded`, `quest_file_chunk_received` | `quest_online_bin` | `quest_online_dat` |
| 3 | `request_quest_start_vm` | `quest_vm_buffer` | tampon VM |
| 4 | `quest_file_chunk_received` en mode défi | `quest_online_bin` | 8C1504BC `quest_dat_load_from_buffer` |

Scripts de zone : 8C173658 `quest_data_create_for_area` est appelée par les tables de modules de
zone ; elle charge un `map_*_<langue>.bin` en emplacement 1 (`quest_data_slot1`) pour la ville et
les zones 1 à 10 et 13 ; rien pour 11, 12, 14, 15. En Ultimate (difficulté 3 avec
`ver2_features_enabled`) elle prend la seconde table. Ce script porte les dialogues des PNJ et des
objets déclencheurs hors quête (les déclencheurs choisissent `quest_data_slot1` quand il n'y a pas
de quête vivante).

Remise à zéro de la carte des étages : 8C1A9EF0 `quest_floor_maps_reset`, appelée par
8C115DB8 `lobby_enter_from_game` (18 étages, `quest_floor_maps[i][0] = i`) ; les opcodes
C4 `map_designate` et F80D `map_designate_ex` ne la touchent pas : elles appellent 8C1503D4
`quest_map_designate` / 8C150438 `quest_map_designate_ex`, qui écrivent `map_variations[étage]` et
la désignation lue par `quest_dat_load_floor_sets` (étage < 0x12 ; prouvé, `tests/mwshc/units/str_SET.cpp`).
Elles doivent donc s'exécuter avant `quest_dat_load`, c'est-à-dire dans le label 0.

Compteur : 8C25BE3C `quest_counter_members_ready` rend 1 si tous les joueurs sont à l'étage 0 et à
moins de 50 unités du meneur, 2 en bataille ou défi à un joueur (prouvé,
`tests/mwshc/units/quest_counter.cpp`).

## 10. Drapeaux de quête et drapeaux d'événement

Drapeaux de quête (`quest_flags`, prouvé `tests/mwshc/units/quest.cpp`) :
- 4 difficultés × 0x80 octets, index 0..0x3FF ;
- drapeau n : r = (n+1) % 8 ; si r > 0, masque `1 << (8 − r)` dans l'octet (n+1)/8 ; si r = 0,
  bit 0 de l'octet (n+1)/8 − 1 (le drapeau 0 est donc le bit 7 de l'octet 0) ;
- en ligne (`get_current_sequence() == 16`) la pose part en 6x75 et n'est appliquée qu'au retour
  (`sub6x75_handler`) ; l'effacement est local ;
- sauvegardés dans `char_file_part2` + 0x44 hors ligne seulement.

Opcodes : 13 `gset`, 14 `gclear`, 15 `grev`, 16 `glet`, 17 `gget` (index W).

Drapeaux d'événement (256 octets dans `guild_card_file` + 0x3214, donc sur la carte mémoire avec
les cartes de guilde ; prouvé, structure `QuestEventFlags` de la preuve) : 8C16FD8C
`qop_D8_set_eventflag`, 8C16FDB4 `qop_E8_set_eventflag2`, 8C171740 `qop_F87F_get_eventflag`,
8C171884 `qop_F884_set_eventflag16`, 8C1718D0 `qop_F885_set_eventflag32`, F896/F897 en lecture,
F8A3/F8A4 et F8BA/F8BB par un tampon intermédiaire.

## 11. Texte et balises

`quest_text_expand_tags` copie la chaîne et appelle `quest_text_expand_tag` à chaque `<`. Une
balise est lue jusqu'à `>` (64 caractères au plus). `<rNN>` écrit R[NN] en décimal ; `color N`
écrit un code de couleur 0..7 ; sinon la table 8C3245C8 donne la fonction : 8C172970
`text_tag_hero_name`, 8C1729EC `text_tag_hero_job`, 8C172A70 `text_tag_time`, 8C172AC4
`text_tag_award_item`, 8C172B2C `text_tag_challenge_title`, 8C172B8C `text_tag_pl_name`, 8C172BC4
`text_tag_pl_job`, 8C172BFC `text_tag_last_word`, 8C172C68 `text_tag_team_name`, 8C172CF4
`text_tag_last_chat` (prouvé). Chaque fonction écrit à `text_tag_out` et l'avance.

Message : 8C16D6E8 `qop_50_message(speaker, texte)` verrouille les fenêtres (`window_ctrl`), puis
si speaker < 100 l'affiche pour ce joueur, sinon cherche l'entité dont l'identifiant de message
vaut speaker (joueur : +0x3C8, PNJ : +0x10C) ; état 4. Sans locuteur trouvé, rien ne s'affiche et
le script continue.

## 12. Second interpréteur : scripts d'événements de set

Les événements des sets (`.evt` ou blocs 3 du `.dat`) ont leur propre petit programme, joué par
`TSetEvtDestroy` (vtable 8C27D614 `TSetEvtDestroy`) quand une vague est détruite. Prouvé,
`tests/mwshc/units/TSetEvtDestroy.cpp`.

| Adresse et nom | | Rôle |
|---|---|---|
| 8C187AEC `TSetEvtDestroy_run_task` | | Lance la vague, attend sa destruction, puis joue le programme de l'événement. |
| 8C187C28 `set_evt_script_set_program` | | Programme `set_evt_script_program` (8C4EC700) et position (8C4EC704). |
| 8C187C40 `set_evt_script_run` | | Lit un octet, appelle `table[op].decode(op)` tant que `set_evt_script_done` (8C4EC708) est nul ; rend `set_evt_script_result` (8C4EC70C). |

Table 8C3255A0, 16 entrées de 8 octets {décodeur, gestionnaire} ; entrées remplies (lues dans
l'image, analyse certaine) :

| Op | Décodeur | Gestionnaire |
|---|---|---|
| 00 | 8C187CAC `set_evt_script_call_op_0` | 8C187DC4 `set_evt_script_op_nop` |
| 01 | idem | 8C187DC8 `set_evt_script_op_end` |
| 08 | 8C187D0C `set_evt_script_call_op_2h` | 8C187DD4 `set_evt_script_op_spawn_objects` (vers 8C09E3C0 `map_object_sets_spawn_group`) |
| 09 | idem | 8C187DE0 `set_evt_script_op_spawn_wave` (vers 8C09E638 `map_enemy_sets_spawn_wave`) |
| 0A | 8C187CC0 `set_evt_script_call_op_1h` | 8C187DEC `evt_send_switch_set_6x05` |
| 0B | idem | 8C187E4C `evt_send_switch_clear_6x05` |
| 0C | 8C187D7C `set_evt_script_call_op_1w` | 8C187E98 `send_trigger_set_event_6x67` |
| 0D | 8C187D0C `set_evt_script_call_op_2h` | 8C187EEC `set_evt_op_stop` |

Les entrées 02–07, 0E, 0F sont nulles ; au-delà de 0x0F commencent des chaînes (pas de table).
Opcode de quête lié : 8C16FFC4 `qop_E3_start_setevt` envoie 6x67 pour lancer un événement.

## 13. Outils de débogage présents dans l'image

- `TQuestScriptChecker` (8C1A7B1C `TQuestScriptChecker_ctor`, 8C1A827C
  `TQuestScriptChecker_start_script`, 8C1A7F40 `TQuestScriptChecker_edit_registers`) : charge un
  script depuis le GD ou un fichier hôte, édite les registres (`quest_set_register`). Créé par
  8C03D594 `TQuestScriptChecker_create`. Analyse certaine (prouvé,
  `tests/mwshc/units/TQuestScriptChecker.cpp`).
- `TSetEvtScriptTest` (8C1875FC `TSetEvtScriptTest_ctor`, 8C1876F0 `TSetEvtScriptTest_run_task`) :
  éditeur des événements de set.
- `qop_F800_debug_F800` (8C1700C4) affiche un message fixe par `qop_50_message`.

Le chemin d'appel vers ces éditeurs depuis le jeu normal est inconnu (menu de débogage
probablement désactivé).

## 14. Table des opcodes

### 14.1 Format de la table

- Adresse : 8C3235C8 ; entrée = 8C3235C8 + 8 × index ; index = opcode (00..FF) ou 0x100 + octet
  après F8 (F800..F8FF). Mot 0 : décodeur ; mot 4 : gestionnaire.
- Remplies : 369 sur 512. Vides ({0, 0}) : 05–07, 0B–0F, 26, 27, 43–4F, 5F, 67, 6F, 9C–9F, A7,
  A9–AF, BD–BF, F3–FF ; F802–F807, F81F, F82F, F832–F837, F83F, F842–F847, **F8BC–F8FF**
  (68 entrées libres d'un seul tenant).
- L'entrée F8 de la première page n'est jamais lue (F8 est le préfixe). F9..FF : lues, vides.
- Lecteurs de la table : l'exécuteur (8C16C658) et les 19 décodeurs ; aucun autre code
  (recherche dans `build/src/`). Chacun a l'adresse 8C3235C8 dans son pool de littéraux (vu pour 8C16C658, 8C16C6F0 et 8C16C704).

Les 369 gestionnaires sont prouvés à l'octet (`symbols/proofs.csv`). Les noms viennent pour la
plupart de newserv (`symbols/function-names.csv`, faits seulement) : le comportement exact est
celui de la preuve, pas celui de la documentation externe.

### 14.2 Familles

| Plage | Famille | Exemples |
|---|---|---|
| 00–04, B1 | contrôle des fils | nop, ret, sync, exit, thread, thread_stg |
| 08–25, E9, EA, F898–F89A | registres et arithmétique | let, leti, add, mod, shift, get_random |
| 28–41 | sauts, appels, switch | jmp, call, jmp_eq, ujmp_gt, switch_jmp |
| 13–17 | drapeaux de quête | gset, gclear, gget |
| 50–5E, C7–CA, D6, D7 | messages, menus, fenêtres, heure | message, list, window_msg, add_msg, gettime |
| 52–55, 92, D4, D5, DD, EB, ED | fondus, sons, musique | fadein, se, bgm, playbgm_epi |
| 60–66, 79–7F, C1, C2, CE, CF, DF | PNJ | npc_crt, npc_talk, npc_crp, npc_param |
| 68–78, A8, B0, C3, D0, EE | joueur | p_setpos, p_move, p_hpstat, pl_add_meseta |
| 80–84, E2, F1, F2, F83A, F83B | caméra | cam_quake, cam_pan, pcam_param |
| 88–97, C4, E1, E4, E5, F82B–F82E | carte, objets, sphères, portes, warps | at_coords_call, unhide_ene, set_floor_handler, unlock_door2 |
| A1–A6, BA, BB | fils de résultat | set_qt_failure, set_qt_success, set_qt_exit |
| B3–B7, D1, DE, F85A, F85B, F86A | objets | item_create, item_check, equip_item |
| D8, E8, F87F, F884, F885, F896, F897, F8A3, F8A4, F8BA, F8BB | drapeaux d'événement | set_eventflag, get_eventflag |
| D9, EF, F0, EC | synchro réseau | sync_register, send_regwork, sw_send |
| F810–F81E, F851, F852, F858, F859, F85E, F85F, F86B–F872, F886, F887, F89E | bataille | ba_set_rules, ba_start, ba_get_score |
| F820–F827, F864, F868, F869, F874, F88D–F88F, F89C, F89D, F8AC, F8B9 | mode défi | cmode_stage, set_cmode_rank, chl_reverser |
| F848–F850, F860, F861 | scores | give_damage_score, kill_score |
| F865–F867, F86C | remise d'objet nominative | award_item_name, award_item_select, award_item_ok |
| F879–F883, F88A, F892–F895, F8AD–F8AF | requêtes sur joueurs et ennemis | get_gender, get_pl_name, get_attack_data |
| F8B0–F8B5 | accès mémoire brut | read1/2/4, write1/2/4 |
| F8B6 | anti-triche | check_for_hacking |

### 14.3 Liste complète

Args : B octet, W mot 16 bits, L long 32 bits, S chaîne ; « n B… » liste précédée de son compte.
Tous les gestionnaires : prouvés.

| Op | Args | Gestionnaire | Op | Args | Gestionnaire |
|---|---|---|---|---|---|
| 00 | — | 8C16CE34 `qop_00_nop` | 01 | — | 8C16CE38 `qop_01_ret` |
| 02 | — | 8C16CE74 `qop_02_sync` | 03 | L | 8C16CE68 `qop_03_exit` |
| 04 | W | 8C16CE80 `qop_04_thread` | 08 | B B | 8C16CE98 `qop_08_let` |
| 09 | B L | 8C16CEB0 `qop_09_leti` | 0A | B W | 8C16CEC0 `qop_0A_leta_letb` |
| 10 | B | 8C16CED8 `qop_10_set` | 11 | B | 8C16CEEC `qop_11_clear` |
| 12 | B | 8C16CF00 `qop_12_rev` | 13 | W | 8C16CF18 `qop_13_gset` |
| 14 | W | 8C16CF24 `qop_14_gclear` | 15 | W | 8C16CF30 `qop_15_grev` |
| 16 | W B | 8C16CF64 `qop_16_glet` | 17 | W B | 8C16CF98 `qop_17_gget` |
| 18 | B B | 8C16CFD0 `qop_18_add` | 19 | B L | 8C16CFF0 `qop_19_addi` |
| 1A | B B | 8C16D008 `qop_1A_sub` | 1B | B L | 8C16D028 `qop_1B_subi` |
| 1C | B B | 8C16D040 `qop_1C_mul` | 1D | B L | 8C16D060 `qop_1D_muli` |
| 1E | B B | 8C16D078 `qop_1E_div` | 1F | B L | 8C16D0A4 `qop_1F_divi` |
| 20 | B B | 8C16D0C8 `qop_20_and` | 21 | B L | 8C16D0E8 `qop_21_andi` |
| 22 | B B | 8C16D100 `qop_22_or` | 23 | B L | 8C16D120 `qop_23_ori` |
| 24 | B B | 8C16D138 `qop_24_xor` | 25 | B L | 8C16D158 `qop_25_xori` |
| 28 | W | 8C16D170 `qop_28_jmp` | 29 | W | 8C16D1D8 `qop_29_call` |
| 2A | W n B… | 8C16D20C `qop_2A_jmp_on` | 2B | W n B… | 8C16D254 `qop_2B_jmp_off` |
| 2C | B B W | 8C16D298 `qop_2C_jmp_eq` | 2D | B L W | 8C16D2CC `qop_2D_jmpi_eq` |
| 2E | B B W | 8C16D2F8 `qop_2E_jmp_ne` | 2F | B L W | 8C16D32C `qop_2F_jmpi_ne` |
| 30 | B B W | 8C16D358 `qop_30_ujmp_gt` | 31 | B L W | 8C16D38C `qop_31_ujmpi_gt` |
| 32 | B B W | 8C16D3B8 `qop_32_jmp_gt` | 33 | B L W | 8C16D3EC `qop_33_jmpi_gt` |
| 34 | B B W | 8C16D418 `qop_34_ujmp_lt` | 35 | B L W | 8C16D44C `qop_35_ujmpi_lt` |
| 36 | B B W | 8C16D478 `qop_36_jmp_lt` | 37 | B L W | 8C16D4AC `qop_37_jmpi_lt` |
| 38 | B B W | 8C16D4D8 `qop_38_ujmp_ge` | 39 | B L W | 8C16D50C `qop_39_ujmpi_ge` |
| 3A | B B W | 8C16D538 `qop_3A_jmp_ge` | 3B | B L W | 8C16D56C `qop_3B_jmpi_ge` |
| 3C | B B W | 8C16D598 `qop_3C_ujmp_le` | 3D | B L W | 8C16D5CC `qop_3D_ujmpi_le` |
| 3E | B B W | 8C16D5F8 `qop_3E_jmp_le` | 3F | B L W | 8C16D62C `qop_3F_jmpi_le` |
| 40 | B n W… | 8C16D658 `qop_40_switch_jmp` | 41 | B n W… | 8C16D690 `qop_41_switch_call` |
| 42 | L | 8C16D6E4 `qop_42_nop_42_stack_push` | 50 | L S | 8C16D6E8 `qop_50_message` |
| 51 | B S | 8C16D7F4 `qop_51_list` | 52 | — | 8C16D948 `qop_52_fadein` |
| 53 | — | 8C16D964 `qop_53_fadeout` | 54 | L | 8C16D980 `qop_54_se` |
| 55 | L | 8C16D998 `qop_55_bgm` | 56 | — | 8C16D9AC `qop_56_nop_56` |
| 57 | — | 8C16D9B0 `qop_57_nop_57` | 58 | L | 8C16D9B4 `qop_58_nop_58` |
| 59 | L | 8C16D9B8 `qop_59_nop_59` | 5A | S | 8C16D9BC `qop_5A_window_msg` |
| 5B | S | 8C16DB24 `qop_5B_add_msg` | 5C | — | 8C16DB88 `qop_5C_mesend` |
| 5D | B | 8C16EA50 `qop_5D_gettime` | 5E | — | 8C16DC68 `qop_5E_winend` |
| 60 | L L | 8C16DCF4 `qop_60_npc_crt` | 61 | L | 8C16E3B4 `qop_61_npc_stop` |
| 62 | L | 8C16E3C0 `qop_62_npc_play` | 63 | L | 8C16E478 `qop_63_npc_kill` |
| 64 | — | 8C16E484 `qop_64_npc_nont` | 65 | — | 8C16E490 `qop_65_npc_talk` |
| 66 | L L | 8C16E24C `qop_66_npc_crp` | 68 | L | 8C16E8BC `qop_68_create_pipe` |
| 69 | L L | 8C16E6F4 `qop_69_p_hpstat` | 6A | L L | 8C16E770 `qop_6A_p_dead` |
| 6B | — | 8C16E7F0 `qop_6B_p_disablewarp` | 6C | — | 8C16E80C `qop_6C_p_enablewarp` |
| 6D | L L | 8C16E674 `qop_6D_p_move` | 6E | L | 8C16E4CC `qop_6E_p_look` |
| 70 | — | 8C16E924 `qop_70_p_action_disable` | 71 | — | 8C16E958 `qop_71_p_action_enable` |
| 72 | L | 8C16E49C `qop_72_disable_movement1` | 73 | L | 8C16E4A8 `qop_73_enable_movement1` |
| 74 | — | 8C16E4B4 `qop_74_p_noncol` | 75 | — | 8C16E4C0 `qop_75_p_col` |
| 76 | L B | 8C16E818 `qop_76_p_setpos` | 77 | — | 8C16F188 `qop_77_p_return_guild` |
| 78 | L | 8C16F194 `qop_78_p_talk_guild` | 79 | L | 8C16F1B8 `qop_79_npc_talk_pl` |
| 7A | L | 8C16F274 `qop_7A_npc_talk_kill` | 7B | L L | 8C16DEA4 `qop_7B_npc_crtpk` |
| 7C | L L | 8C16DEDC `qop_7C_npc_crppk` | 7D | L L | 8C16DF98 `npc_spawn_all` |
| 7E | L L | 8C16E668 `qop_7E_p_look_at` | 7F | L L | 8C16E2F8 `qop_7F_npc_crp_id` |
| 80 | — | 8C16E3CC `qop_80_cam_quake` | 81 | — | 8C16E46C `qop_81_cam_adj` |
| 82 | — | 8C16E3D8 `qop_82_cam_zmin` | 83 | — | 8C16E3E4 `qop_83_cam_zmout` |
| 84 | L L | 8C16E408 `qop_84_cam_pan` | 85 | — | 8C16E3F0 `qop_85_game_lev_super_nop_85` |
| 86 | — | 8C16E3FC `qop_86_game_lev_reset_nop_86` | 87 | L L | 8C16E8C8 `qop_87_pos_pipe` |
| 88 | B B | 8C16E98C `qop_88_if_zone_clear` | 89 | B | 8C16E9D8 `qop_89_chk_ene_num` |
| 8A | B | 8C16EA00 `qop_8A_unhide_obj` | 8B | B | 8C16EA28 `qop_8B_unhide_ene` |
| 8C | B | 8C16EA8C `qop_8C_at_coords_call` | 8D | B | 8C16EB4C `qop_8D_at_coords_talk` |
| 8E | B | 8C16EC0C `qop_8E_col_npcin` | 8F | B | 8C16ECCC `qop_8F_col_npcinr` |
| 90 | L | 8C16F280 `qop_90_switch_on` | 91 | L | 8C16F28C `qop_91_switch_off` |
| 92 | L | 8C16F298 `qop_92_playbgm_epi` | 93 | L | 8C16F2B0 `qop_93_set_mainwarp` |
| 94 | B B | 8C16EDA0 `qop_94_set_obj_param` | 95 | L L | 8C16F374 `qop_95_set_floor_handler` |
| 96 | L | 8C16F380 `qop_96_clr_floor_handler` | 97 | B | 8C16EE78 `qop_97_col_plinaw` |
| 98 | — | 8C16EFD0 `qop_98_hud_hide` | 99 | — | 8C16F010 `qop_99_hud_show` |
| 9A | — | 8C16F054 `qop_9A_cine_enable` | 9B | — | 8C16F060 `qop_9B_cine_disable` |
| A0 | L S | 8C16F06C `qop_A0_nop_A0_debug` | A1 | L | 8C16F38C `qop_A1_set_qt_failure` |
| A2 | L | 8C16F398 `qop_A2_set_qt_success` | A3 | — | 8C16F3B0 `qop_A3_clr_qt_failure` |
| A4 | — | 8C16F3BC `qop_A4_clr_qt_success` | A5 | L | 8C16F3A4 `qop_A5_set_qt_cancel` |
| A6 | — | 8C16F3C8 `qop_A6_clr_qt_cancel` | A8 | L L | 8C16E4D8 `qop_A8_pl_walk` |
| B0 | L L | 8C16F3D4 `qop_B0_pl_add_meseta` | B1 | W | 8C16CE8C `qop_B1_thread_stg` |
| B2 | B | 8C16F42C `qop_B2_del_obj_param` | B3 | B B | 8C16F444 `qop_B3_item_create` |
| B4 | B B | 8C16F4F8 `qop_B4_item_create2` | B5 | B B | 8C16F61C `qop_B5_item_delete` |
| B6 | B B | 8C16F7BC `qop_B6_item_delete2` | B7 | B B | 8C16F97C `qop_B7_item_check` |
| B8 | L | 8C16FC68 `qop_B8_setevt` | B9 | B | 8C16FC98 `qop_B9_get_difficulty_level_v1` |
| BA | L | 8C16FCC0 `qop_BA_set_qt_exit` | BB | — | 8C16FCCC `qop_BB_clr_qt_exit` |
| BC | S | 8C16FCD8 `qop_BC_nop_BC` | C0 | L L | 8C16E584 `qop_C0_particle` |
| C1 | L S | 8C16F108 `qop_C1_npc_text` | C2 | — | 8C16EFAC `qop_C2_npc_chkwarp` |
| C3 | — | 8C16EFB8 `qop_C3_pl_pkoff` | C4 | B | 8C16FB18 `qop_C4_map_designate` |
| C5 | — | 8C16FB4C `qop_C5_masterkey_on` | C6 | — | 8C16FB60 `qop_C6_masterkey_off` |
| C7 | — | 8C16FB74 `qop_C7_window_time` | C8 | — | 8C16FBA4 `qop_C8_winend_time` |
| C9 | B | 8C16FBD4 `qop_C9_winset_time` | CA | B | 8C16FBEC `qop_CA_getmtime` |
| CB | L L S | 8C16FC14 `qop_CB_set_quest_board_handler` | CC | L | 8C16FC40 `qop_CC_clear_quest_board_handler` |
| CD | L L | 8C16E5EC `qop_CD_particle_id` | CE | L L | 8C16E0EC `qop_CE_npc_crptalk_id` |
| CF | — | 8C16F17C `qop_CF_npc_lang_clean` | D0 | — | 8C16EFC4 `qop_D0_pl_pkon` |
| D1 | B B | 8C16FA44 `qop_D1_pl_chk_item2` | D2 | — | 8C16FCDC `qop_D2_enable_mainmenu` |
| D3 | — | 8C16FCFC `qop_D3_disable_mainmenu` | D4 | — | 8C16FD1C `qop_D4_start_battlebgm` |
| D5 | — | 8C16FD54 `qop_D5_end_battlebgm` | D6 | S | 8C16DA74 `qop_D6_disp_msg_qb` |
| D7 | — | 8C16DB00 `qop_D7_close_msg_qb` | D8 | L L | 8C16FD8C `qop_D8_set_eventflag` |
| D9 | L L | 8C16FDE8 `qop_D9_sync_register` | DA | — | 8C16FF0C `qop_DA_set_returnhunter` |
| DB | — | 8C16FF18 `qop_DB_set_returncity` | DC | — | 8C16F114 `qop_DC_load_pvr` |
| DD | — | 8C16F148 `qop_DD_load_midi` | DE | B | 8C16FF24 `qop_DE_item_detect_bank` |
| DF | L L | 8C16DD28 `qop_DF_npc_param` | E0 | — | 8C16FFB8 `qop_E0_pad_dragon` |
| E1 | L | 8C16F2D0 `qop_E1_clear_mainwarp` | E2 | L | 8C16F2E8 `qop_E2_pcam_param` |
| E3 | L L | 8C16FFC4 `qop_E3_start_setevt` | E4 | — | 8C16FFEC `qop_E4_warp_on` |
| E5 | — | 8C16FFF8 `qop_E5_warp_off` | E6 | B | 8C170004 `qop_E6_get_client_id` |
| E7 | B | 8C17001C `qop_E7_get_leader_id` | E8 | L B | 8C16FDB4 `qop_E8_set_eventflag2` |
| E9 | B B | 8C16D188 `qop_E9_mod2` | EA | B L | 8C16D1B4 `qop_EA_modi2` |
| EB | L | 8C16F2A4 `qop_EB_enable_bgmctrl` | EC | B | 8C170034 `qop_EC_sw_send` |
| ED | — | 8C170094 `qop_ED_create_bgmctrl` | EE | L | 8C16F3FC `qop_EE_pl_add_meseta2` |
| EF | L L | 8C16FE0C `qop_EF_sync_register2` | F0 | L L | 8C16FE40 `qop_F0_send_regwork` |
| F1 | L | 8C16FE74 `qop_F1_leti_fixed_camera` | F2 | — | 8C16FF00 `qop_F2_default_camera_pos1` |
| F800 | — | 8C1700C4 `qop_F800_debug_F800` | F801 | B S | 8C171E3C `qop_F801_set_chat_callback` |
| F808 | B | 8C1700F4 `qop_F808_get_difficulty_level_v2` | F809 | B | 8C17011C `qop_F809_get_number_of_players` |
| F80A | B B | 8C170144 `qop_F80A_get_coord_of_player` | F80B | — | 8C1701AC `qop_F80B_enable_map` |
| F80C | — | 8C1701B8 `qop_F80C_disable_map` | F80D | B | 8C1701C4 `qop_F80D_map_designate_ex` |
| F80E | L | 8C17020C `qop_F80E_disable_weapon_drop` | F80F | L | 8C170230 `qop_F80F_enable_weapon_drop` |
| F810 | L | 8C170254 `qop_F810_ba_initial_floor` | F811 | — | 8C17029C `qop_F811_set_ba_rules` |
| F812 | L | 8C1702B0 `qop_F812_ba_set_tech_disk_mode` | F813 | L | 8C1702D4 `qop_F813_ba_set_weapon_and_armor_mode` |
| F814 | L | 8C1702F8 `qop_F814_ba_set_forbid_mags` | F815 | L | 8C17031C `qop_F815_ba_set_tool_mode` |
| F816 | L | 8C170340 `qop_F816_ba_set_trap_mode` | F817 | L | 8C170364 `qop_F817_ba_set_unused_F817` |
| F818 | L | 8C170388 `qop_F818_ba_set_respawn` | F819 | L | 8C1703AC `qop_F819_ba_set_replace_char` |
| F81A | L | 8C1703D0 `qop_F81A_ba_dropwep` | F81B | L | 8C1703F4 `qop_F81B_ba_teams` |
| F81C | S | 8C170418 `qop_F81C_ba_start` | F81D | L | 8C170C48 `qop_F81D_death_lvl_up` |
| F81E | L | 8C170C54 `qop_F81E_ba_set_meseta_drop_mode` | F820 | L | 8C17042C `qop_F820_cmode_stage` |
| F821 | B | 8C170450 `qop_F821_nop_F821` | F822 | B | 8C1704C8 `qop_F822_nop_F822` |
| F823 | L | 8C1704CC `qop_F823_set_cmode_char_template` | F824 | L | 8C1704D8 `qop_F824_set_cmode_diff` |
| F825 | B | 8C1704E4 `qop_F825_exp_multiplication` | F826 | B | 8C17051C `qop_F826_if_player_alive_cm` |
| F827 | B | 8C170544 `qop_F827_get_user_is_dead` | F828 | B B | 8C170590 `qop_F828_go_floor` |
| F829 | B B | 8C170620 `qop_F829_get_num_kills` | F82A | B | 8C17066C `qop_F82A_reset_kills` |
| F82B | L L | 8C17069C `qop_F82B_unlock_door2` | F82C | L L | 8C1706E0 `qop_F82C_lock_door2` |
| F82D | B | 8C170724 `qop_F82D_if_switch_not_pressed` | F82E | B | 8C170758 `qop_F82E_if_switch_pressed` |
| F830 | B | 8C17056C `qop_F830_control_dragon` | F831 | — | 8C170584 `qop_F831_release_dragon` |
| F838 | B | 8C17078C `qop_F838_shrink` | F839 | B | 8C1707D8 `qop_F839_unshrink` |
| F83A | B | 8C170824 `qop_F83A_set_shrink_cam1` | F83B | B | 8C1708B8 `qop_F83B_set_shrink_cam2` |
| F83C | B | 8C170990 `qop_F83C_display_clock2` | F83D | L | 8C170C70 `qop_F83D_set_area_total` |
| F83E | L | 8C170C7C `qop_F83E_delete_area_title` | F840 | — | 8C17094C `qop_F840_load_npc_data` |
| F841 | W | 8C170958 `qop_F841_get_npc_data` | F848 | B | 8C1709A8 `qop_F848_give_damage_score` |
| F849 | B | 8C1709E0 `qop_F849_take_damage_score` | F84A | B | 8C170A18 `qop_F84A_enemy_give_score` |
| F84B | B | 8C170A50 `qop_F84B_enemy_take_score` | F84C | B | 8C170A88 `qop_F84C_kill_score` |
| F84D | B | 8C170AC0 `qop_F84D_death_score` | F84E | B | 8C170AF8 `qop_F84E_enemy_kill_score` |
| F84F | B | 8C170B30 `qop_F84F_enemy_death_score` | F850 | B | 8C170B68 `qop_F850_meseta_score` |
| F851 | B | 8C170BA0 `qop_F851_ba_set_trap_count` | F852 | L | 8C170BD8 `qop_F852_ba_set_target` |
| F853 | — | 8C170C88 `qop_F853_reverse_warps` | F854 | — | 8C170C94 `qop_F854_unreverse_warps` |
| F855 | — | 8C170CA0 `qop_F855_set_ult_map` | F856 | — | 8C170CAC `qop_F856_unset_ult_map` |
| F857 | S | 8C170CB8 `qop_F857_set_area_title` | F858 | — | 8C170CC4 `qop_F858_ba_show_self_traps` |
| F859 | — | 8C170CD0 `qop_F859_ba_hide_self_traps` | F85A | L | 8C170CDC `qop_F85A_equip_item` |
| F85B | L L | 8C170D3C `qop_F85B_unequip_item` | F85C | — | 8C170D54 `qop_F85C_qexit2` |
| F85D | L | 8C170D80 `qop_F85D_set_allow_item_flags` | F85E | L | 8C170D8C `qop_F85E_ba_enable_sonar` |
| F85F | L | 8C170DAC `qop_F85F_ba_use_sonar` | F860 | — | 8C170DB8 `qop_F860_clear_score_announce` |
| F861 | L | 8C170DD8 `qop_F861_set_score_announce` | F862 | L L S | 8C170E00 `qop_F862_give_s_rank_weapon` |
| F863 | L | 8C170E88 `qop_F863_get_mag_levels` | F864 | L S | 8C170F50 `qop_F864_cmode_rank` |
| F865 | — | 8C170F60 `qop_F865_award_item_name` | F866 | — | 8C170F8C `qop_F866_award_item_select` |
| F867 | B | 8C170FB8 `qop_F867_award_item_give_to` | F868 | B B | 8C17100C `qop_F868_set_cmode_rank` |
| F869 | B B | 8C171104 `qop_F869_check_rank_time` | F86A | B B | 8C1711C0 `qop_F86A_item_create_cmode` |
| F86B | B | 8C171264 `qop_F86B_ba_set_box_drop_area` | F86C | B | 8C17127C `qop_F86C_award_item_ok` |
| F86D | — | 8C1712C4 `qop_F86D_ba_set_trapself` | F86E | — | 8C1712D0 `qop_F86E_ba_clear_trapself` |
| F86F | L | 8C170BEC `qop_F86F_ba_set_lives` | F870 | L | 8C170C00 `qop_F870_ba_set_max_tech_level` |
| F871 | L | 8C170C18 `qop_F871_ba_set_char_level` | F872 | L | 8C170C30 `qop_F872_ba_set_time_limit` |
| F873 | B | 8C1712DC `qop_F873_dark_falz_is_dead` | F874 | L S | 8C171314 `qop_F874_set_cmode_rank_override` |
| F875 | B | 8C1713BC `qop_F875_enable_stealth_suit_effect` | F876 | B | 8C171404 `qop_F876_disable_stealth_suit_effect` |
| F877 | B | 8C17144C `qop_F877_enable_techs` | F878 | B | 8C171480 `qop_F878_disable_techs` |
| F879 | B B | 8C1714B8 `qop_F879_get_gender` | F87A | B B | 8C171530 `qop_F87A_get_chara_class` |
| F87B | B B | 8C171624 `qop_F87B_take_slot_meseta` | F87C | B | 8C171698 `qop_F87C_get_guild_card_file_creation_time` |
| F87D | B | 8C1716CC `qop_F87D_kill_player` | F87E | B | 8C1716FC `qop_F87E_get_serial_number` |
| F87F | B B | 8C171740 `qop_F87F_get_eventflag` | F880 | B | 8C171780 `qop_F880_set_trap_damage` |
| F881 | B | 8C1717BC `qop_F881_get_pl_name` | F882 | B | 8C17181C `qop_F882_get_pl_job` |
| F883 | B B | 8C171060 `qop_F883_get_player_proximity` | F884 | L B | 8C171884 `qop_F884_set_eventflag16` |
| F885 | L B | 8C1718D0 `qop_F885_set_eventflag32` | F886 | B B | 8C17191C `qop_F886_ba_get_place` |
| F887 | B B | 8C171954 `qop_F887_ba_get_score` | F888 | — | 8C171988 `qop_F888_enable_win_pfx` |
| F889 | — | 8C171994 `qop_F889_disable_win_pfx` | F88A | B B | 8C1719A0 `qop_F88A_get_player_status` |
| F88B | B S | 8C171BB0 `qop_F88B_send_mail` | F88C | B | 8C171CC0 `qop_F88C_get_game_version` |
| F88D | B | 8C171CD4 `qop_F88D_chl_set_timerecord` | F88E | B | 8C171CEC `qop_F88E_chl_get_timerecord` |
| F88F | B | 8C171D14 `qop_F88F_set_cmode_grave_rates` | F890 | — | 8C16F2DC `qop_F890_clear_mainwarp_all` |
| F891 | L | 8C171ED0 `qop_F891_load_enemy_data` | F892 | W | 8C171EDC `qop_F892_get_physical_data` |
| F893 | W | 8C171F0C `qop_F893_get_attack_data` | F894 | W | 8C171F3C `qop_F894_get_resist_data` |
| F895 | W | 8C171F6C `qop_F895_get_movement_data` | F896 | B B | 8C171F9C `qop_F896_get_eventflag16` |
| F897 | B B | 8C172000 `qop_F897_get_eventflag32` | F898 | B B | 8C172064 `qop_F898_shift_left` |
| F899 | B B | 8C172084 `qop_F899_shift_right` | F89A | B B | 8C1720A4 `qop_F89A_get_random` |
| F89B | — | 8C172100 `qop_F89B_reset_map` | F89C | B | 8C172178 `qop_F89C_disp_chl_retry_menu` |
| F89D | — | 8C1721CC `qop_F89D_chl_reverser` | F89E | L | 8C1721D8 `qop_F89E_ba_forbid_scape_dolls` |
| F89F | B | 8C1721F8 `qop_F89F_player_recovery` | F8A0 | — | 8C172234 `qop_F8A0_disable_bosswarp_option` |
| F8A1 | — | 8C172240 `qop_F8A1_enable_bosswarp_option` | F8A2 | B | 8C17224C `qop_F8A2_is_bosswarp_opt_disabled` |
| F8A3 | — | 8C172284 `qop_F8A3_load_serial_number_to_flag_buf` | F8A4 | B | 8C1722B0 `qop_F8A4_write_flag_buf_to_event_flags` |
| F8A5 | B | 8C1722FC `qop_F8A5_set_chat_callback_no_filter` | F8A6 | B | 8C172388 `qop_F8A6_set_symbol_chat_collision` |
| F8A7 | B B | 8C17247C `qop_F8A7_set_shrink_size` | F8A8 | L | 8C17251C `qop_F8A8_death_tech_lvl_up2` |
| F8A9 | B | 8C172530 `qop_F8A9_vol_opt_is_dead` | F8AA | B | 8C17255C `qop_F8AA_is_there_grave_message` |
| F8AB | B | 8C1725C0 `qop_F8AB_get_ba_record` | F8AC | B | 8C17267C `qop_F8AC_get_cmode_prize_rank` |
| F8AD | B | 8C1726B8 `qop_F8AD_get_number_of_players2` | F8AE | B | 8C1726D0 `qop_F8AE_party_has_name` |
| F8AF | B | 8C172724 `qop_F8AF_someone_has_spoken` | F8B0 | B B | 8C17277C `qop_F8B0_read1` |
| F8B1 | B B | 8C172798 `qop_F8B1_read2` | F8B2 | B B | 8C1727B4 `qop_F8B2_read4` |
| F8B3 | B B | 8C1727CC `qop_F8B3_write1` | F8B4 | B B | 8C1727E0 `qop_F8B4_write2` |
| F8B5 | B B | 8C1727F4 `qop_F8B5_write4` | F8B6 | B | 8C172808 `qop_F8B6_check_for_hacking` |
| F8B7 | B | 8C1728CC `qop_F8B7_unknown_F8B7` | F8B8 | — | 8C1728E4 `qop_F8B8_disable_retry_menu` |
| F8B9 | — | 8C1728F0 `qop_F8B9_chl_recovery` | F8BA | — | 8C1728FC `qop_F8BA_load_guild_card_file_creation_time_to_flag_buf` |
| F8BB | B | 8C172924 `qop_F8BB_write_flag_buf_to_event_flags2` |  | |  |

## 15. Points d'accroche

1. **Ajouter un opcode** (analyse certaine sur le mécanisme ; non essayé en émulateur).
   - Choisir une entrée vide, de préférence dans F8BC–F8FF (aucun script d'origine ne peut les
     utiliser, puisqu'elles plantent). Entrée = 8C3235C8 + 8 × (0x100 + n).
   - Mot 0 : un décodeur existant qui donne le format voulu (§ 5). Le décodeur fixe la
     consommation d'octets du script ; le gestionnaire reçoit les arguments dans r4..r7.
   - Mot 4 : l'adresse du nouveau gestionnaire. Il est atteint par `jmp` depuis le décodeur, avec
     PR pointant dans l'exécuteur : un `rts` normal suffit. Il peut lire et écrire
     `quest_registers` (pointeur en 8C4EBF08), `quest_pc` (8C4EBF20) et poser
     `quest_thread_state` (8C4EBF28) à 1 pour rendre la main jusqu'à la trame suivante.
   - Masquer les arguments B (extu.b) : ils arrivent signe-étendus.
   - La table est en `.data` (`rw-`) : on peut la patcher dans 1ST_READ (décalage fichier =
     adresse − 8C010000) ou l'écrire à l'exécution. Le code du gestionnaire doit aller dans une zone
     libre (voir [40-patch-sh4.md](40-patch-sh4.md) ; éviter 8C004000–8C007FFF, piège 4).
2. **Remplacer un opcode** : écrire le mot 4 de son entrée. Aucun gestionnaire n'est appelé en
   direct, sauf `qop_50_message` (appelé par `qop_5B_add_msg` et `qop_F800_debug_F800`) : changer
   l'entrée 50 ne change pas ces deux appels.
3. **Tracer le script** : un seul point de passage, l'appel indirect de 8C16C658
   `quest_thread_execute` (jsr @r0 en 8C16C69A, opcode dans r4). Remplacer le littéral de table en
   8C16C6CC par une table copiée détourne aussi tous les opcodes, mais les décodeurs gardent
   chacun leur littéral vers 8C3235C8 (le gestionnaire viendrait de l'ancienne table).
4. **Lire ou forcer un registre** depuis du code C : `quest_get_register(quest_data, i)` /
   `quest_set_register(quest_data, i, v)` ; registre de succès R255.
5. **Changer le fichier chargé** : `quest_set_file_names` (noms), `quest_script_create` (source),
   `quest_area_files` 8C324710 et `quest_area_files_ult` 8C324788 (scripts de zone).
6. **Nouvelle balise de texte** : remplacer une paire de la table 8C3245C8 (12 paires ; la boucle
   de recherche a 12 en dur).
7. **Fil à chaque changement d'étage** : `quest_floor_handlers` (opcode 95) ou un appel dans
   `TQuestThread_create_floor_handler`.
8. **Script d'événement** : 10 entrées vides dans la table 8C3255A0 (02–07, 0E, 0F).

## 16. Pièges

1. **Entrée vide = plantage** : l'exécuteur appelle le mot 0 sans test ; {0, 0} fait `jsr @0`.
   Un script avec un opcode inconnu (ou décalé d'un octet) plante la console.
2. **Pas de contrôle de pile** : `call` et `switch_call` empilent sans borne ; au-delà de 16 niveaux
   l'écriture déborde de 8C4EBF34–8C4EBF73 sur les globales suivantes, et le contexte n'en sauve
   que 0x40 octets.
3. **Tampons de pile fixes** : S → 1024 octets, LLS → 512, liste W n B… → 18 octets, liste
   B n W… → 17 mots ; n vient du script (jusqu'à 255) : débordement de pile possible.
4. **Contrôle anti-triche** : 8C172808 `qop_F8B6_check_for_hacking` met le bit 0 du registre si
   un seul mot de 8C004000–8C007FFF (0x1000 mots) est non nul ; bits 1, 2, 3, 4 : fichiers de
   triche sur carte mémoire (8C26B268 `hack_check_vmu_cheat_files`), périphériques
   (8C26B3E8 `hack_check_peripherals`), drapeau 8C4EBD54, objet spécial du joueur. Un patch logé
   dans cette zone est vu par les quêtes qui testent F8B6.
5. **write1/2/4 bogués** (prouvé) : 8C1727CC `qop_F8B3_write1`, 8C1727E0 `qop_F8B4_write2`,
   8C1727F4 `qop_F8B5_write4` ignorent leur premier argument et écrivent R[r] à l'adresse R[r]. Les
   lectures F8B0–F8B2 (R[d] = *R[a]) sont correctes.
6. **`>` hors balise** : `quest_text_expand_tags` boucle sans fin sur un `>` isolé.
7. **Label absent** : `TQuestThread_ctor` boucle sans fin si labels[label] = -1 ; `jmp` sur un
   label hors table lit n'importe quoi.
8. **Étage > 17** : `quest_set_floor_handler` et `quest_clear_floor_handler` bouclent sans fin.
9. **Registres partagés** : tous les fils d'un `TQuestData` voient les mêmes registres ; le script de
   zone (emplacement 1) a les siens. `sub6x77_handler` n'écrit que dans `quest_data`.
10. **Globales volatiles** : `quest_registers`, `quest_pc`… ne valent que pendant
    `quest_thread_execute`. Hors de là, passer par `quest_data->st` (+0x28) ; `quest_context_save`
    remet à 0 les globales de fenêtres.
11. **Sauts de queue** : décodeurs et beaucoup de gestionnaires finissent par `jmp` ; un point
    d'arrêt sur un gestionnaire ne voit pas le décodeur dans PR.
12. **Vtable** : la méthode n est au mot n + 2 (`vtable[3]` = `run_task`).
13. **Champs de `TQuestThread`** (corrigés en phase 139, `symbols/analysis-fields.csv`) : +0x20 est
    `bytecode`, le pointeur de code (le menu est en +0x30) ; +0x64 n'a plus de nom. 8C174B68
    `TQuestThread_is_list_confirmed` reçoit en fait la fenêtre `TObjItemOKWindow` (`st.ok_window`) :
    son préfixe est trompeur. Se fier à la preuve `tests/mwshc/units/TQuestThread.cpp`.
14. **`qop_0A_leta_letb`** a le décodeur B W (3 octets d'arguments) mais n'utilise que l'octet bas
    du mot : changer le décodeur décale tout le script.
15. **Dumps** : `pso-ram.bin` (vierge) montre un script en cours ; les 22 autres viennent d'un serveur
    qui patche la sortie de quête. Ne pas en tirer de valeurs « normales » d'`is_in_quest`,
    `dat_source_type` ou des registres de résultat.
16. **Ordre de démarrage** : le fil du label 0 s'exécute (une trame) **avant** `quest_dat_load` et
    avant le chargement de la zone : à ce moment les ennemis et objets du `.dat` n'existent pas.

## 17. Zones inconnues

- Rôle de 8C4EBF24, 8C4EBF2C et des octets +0x70..+0x75 du contexte (copiés seulement).
- Sens exact de nombreux opcodes à effet de bord hors de cette unité (PNJ, caméra, bataille) : la
  preuve donne le code, pas toujours l'intention ; voir le gestionnaire dans
  `tests/mwshc/units/quest_opcodes.cpp`.
- Chemin vers `TQuestScriptChecker` et `TSetEvtScriptTest` en jeu normal.
- Rôle des champs +0x24 à +0x34 de l'en-tête au-delà de ceux lus par `TQuestListVM` (description
  longue, etc.) : non lus par le code relu ici.
- Valeurs 2 et 4 de `dat_source_type` : la différence de traitement du `.dat` (2 : copie par étage ;
  4 : `quest_dat_load_from_buffer`) est lue, l'intention (mode défi) est probable.

## 18. Auto-contrôle

Tirage de 20 entrées de la table des opcodes parmi les 369 remplies (`random.seed(2026)`,
`random.sample`). Pour chacune : (1) les deux mots relus dans `build/baserom.bin` à 8C3235C8 + 8 × index
égalent le décodeur et le gestionnaire du tableau § 14.3 ; (2) le gestionnaire figure dans
`symbols/proofs.csv` ; (3) son nombre de paramètres dans `symbols/signatures.csv` égale l'arité du
décodeur ; (4) la ligne du document porte la bonne paire adresse-nom.

Entrées tirées : 53, CC, F84C, F851, F896, 3E, 8C, F87E, F889, F867, F813, F870, F863, F840, F877,
F81D, 94, 01, F885, 33. Résultat : **20 / 20** conformes sur les quatre contrôles.

Contrôles faits en plus pendant la rédaction : désassemblage de 8C16C6F0, 8C16C704, 8C16CE98 et de la
boucle 8C16C658 (préfixe F8, jsr par la table, rechargement de l'état) ; vtable 8C27B77C relue (mots 0
et 1 nuls) ; table 8C3255A0 relue jusqu'à l'entrée 0x27 ; `python3 tools/arch_check.py` : 0 erreur.
