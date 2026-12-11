# Phase 139, lot 2 : relecture contradictoire de docs/arch/

_2026-12-11. US2 de `specs/138-cloture/`. Seuls `docs/arch/` et ce document changent. Rien dans
`symbols/`, `tests/`, `build/`._

## 1. Résultat

- 60 affirmations tirées (graine 139), marquées **prouvé** ou **analyse certaine**, vérifiées contre
  l'image (`build/baserom.bin`), les preuves (`tests/mwshc/`, `symbols/proofs.csv`), `build/decomp/`,
  `build/src/` et `symbols/`.
- Verdicts : **53 justes, 6 imprécis, 1 faux, 0 niveau surévalué**.
- Taux d'erreur : faux ou surévalué 1/60 (1,7 %) ; en comptant les imprécis 7/60 (11,7 %).
- En vérifiant les lignes voisines (même table, même nature), j'ai trouvé d'autres erreurs. La plus
  grave est un niveau surévalué : un `near` noté « prouvé » dans 30-jeu. Il y a aussi 13 tailles
  fausses dans la même table, une table de couleurs à la mauvaise adresse, citée 4 fois dans 37-menus,
  et un opcode rangé à tort parmi ceux qui lancent un fil de quête (§4).
- L'exemple de `docs/arch/41-patch-recette.md` est juste en entier : listing, octets, 69 octets changés,
  positions dans le fichier du disque, détour (§3).
- Les règles d'ABI de `docs/arch/40-patch-sh4.md` concordent avec docs/45 (§3.2).
- `python3 tools/arch_check.py` : 0 erreur (§6).

## 2. Méthode

- Tirage : `pso/scratch/p139/lot2/tirage.py` (brouillon durable), sortie `tirage.tsv`.
  - Un candidat est une ligne d'un des 18 docs de sujet qui contient « prouvé » ou « analyse certaine »
    et cite au moins une adresse, un fichier, un pattern ou un offset.
  - Sont exclues les légendes de niveau et les négations (« non prouvé »).
  - Quotas : 2 par doc. Plus pour les docs qui servent le plus à patcher : 22 → 8, 36 → 8, 10 → 7,
    40 → 7, 41 → 3, 21 → 3.
  - Tirage `random.Random(139)` sans remise, doc par doc, dans l'ordre alphabétique.
  - Un premier essai de filtre, sans l'exclusion des négations, tirait des légendes. Je l'ai corrigé
    avant toute vérification, puis le tirage est resté fixe.
- Vérification : je cherche d'abord l'erreur. J'ai relu les octets aux adresses citées (désassemblage
  `sh-elf-objdump`), le corps de la preuve (`@addr`) et la présence dans `symbols/proofs.csv`.
  J'ai compté les mots de l'image qui citent une adresse. Les tables entières voisines d'un tirage ont
  été relues par script : 61 commandes, 146 sous-commandes, 86 slots de `TObjAction`, 18 sockets.
- Classement :
  - **juste** ;
  - **imprécis** : vrai sur le fond, mais un détail utile pour un patch est faux ou manque ;
  - **faux** : un offset, une adresse, un nombre ou un sens d'appel est faux ;
  - **niveau surévalué**.
- Les tirages T16 à T50 ont été vérifiés en parallèle par deux copies de l'agent (lecture seule). Leurs
  notes détaillées sont dans le brouillon (`verif-T16-T35.md`, `verif-T36-T50.md`).
  - J'ai revérifié contre le code chaque erreur qu'elles signalaient avant de la corriger.
  - J'ai aussi contre-vérifié deux tirages qu'elles jugeaient justes : T17 (mot 8C2F31C8, numéro 0x88)
    et T34 (+0xBC, +0xCC, +0xC8).
- Les numéros de ligne du tableau sont ceux d'avant les corrections.

## 3. Exemple de 41-patch-recette et règles d'ABI

### 3.1 Exemple 6x87, refait en entier

Fichiers : `pso/scratch/p139/lot2/exemple41/` (`patch_6x87.cpp`, `patch.o`, `patch.elf`, `patch.bin`,
`applique.py`, `ph_mod.cpp`).

| Point | Doc | Refait | Verdict |
|---|---|---|---|
| preuve de 8C03B6B8 `sub6x87_handler` | `tests/mwshc/player_handlers.cpp`, `-O4` | `@addr` l.147, `@flags -O4` | juste |
| étendue 8C03B6B8..8C03B6F8 | code 50 octets, pool 8C021EF8 / 0x514 / 0x518 | `functions.csv` 50 ; pool en 8C03B6EC..8C03B6F7 | juste |
| un seul mot cite 8C03B6B8 | 8C2F90F0 ; entrée 8C2F90EC `87 00 07 00` | `--where` : 1 mot ; octets `8700 0700 b8b6 038c` | juste |
| appel par 8C037048 `dispatch_subcommand` | `jsr @r0 ; mov r11,r4` en 8C0370B4 | octets relus | juste |
| `mw_compare.py --diff` | 76 octets, DIFF at +0x8 (62 bytes) | identique ; base : 7 MATCH | juste |
| compilation et édition des liens | commandes du §6.4 | elles marchent telles quelles | juste |
| listing lié | 38 instructions + pool | identique, instruction par instruction | juste |
| octets en 8C296D00..8C296D4B | 19 mots | identiques (`patch.bin`, 76 octets) | juste |
| zone vide | 76 × `00` | `assert` vrai ; zone de zéros 8C296BA0..8C299674 | juste |
| copie patchée | 69 octets différents | `cmp -l` : 69, de 8C296D00 à 8C2F90F2 | juste |
| fichier du disque | positions 0x286D00 et 0x2E90F0 | adresse − 8C010000 : identiques | juste |
| détour 8C03B6B8 | `01 d0 2b 40 09 00 09 00 00 6d 29 8c` | `mov.l @(4,pc)` → 8C03B6C0, mot aligné sur 4 ; octets d'origine identiques ; aucune branche vers 8C03B6B8..8C03B6C3 | juste |
| essai SHC sur MACL (§7) | MACL sauvé par SHC | refait (`tools/shc.sh`) : `STS.L MACL,@-R15` en prologue | juste |

`build/baserom.bin` n'a pas été modifié : la copie patchée était dans le brouillon jetable.

### 3.2 Règles d'ABI de 40-patch-sh4 contre docs/45

Relu : 40 §1.4, §2.1 à §2.6, §3.1 à §3.4, contre P1.1, P1.2, P1.3, P1.5, P1.6, P1.24, P2.1, P2.2,
P2.5, P2.6, P2.7, P2.8, P2.10, P2.11, P2.13, P2.19, P4.12 à P4.15 et P7.1.

- Concordent : registres d'arguments, 5ᵉ argument en `@r15`, flottants fr4..fr11, registres conservés,
  MACH/MACL détruits en mwshc, prologue et épilogue, alignements (11 731 sur 11 732), pools 32 bits
  seulement, variadiques, drapeau des destructeurs, appel terminal sans `braf` ni `bsr`, vtable à deux
  mots nuls, slot = (déplacement − 8) / 4, vptr en +0x18 (551 appels sur 753), séquences d'appel
  virtuel, triplet `__ptmf` en r0, ajusteur de 12 octets.
- Les niveaux concordent : 40 dit « essai » ou « observé » là où docs/45 dit « observé » (P2.10
  structure rendue, P2.19 retour étroit, alignement SHC).
- Exemple de la vtable `TObjPlayer` (40 §2.4) relu : mots 8C26C844, 8C26C848, 8C26C930 ; 1 et 135 mots
  citants. Juste.
- Point non tranché : 40 ne dit pas si SHC conserve MACH. L'essai n'a porté que sur MACL ; MACH
  n'apparaît dans aucune des deux colonnes SHC.

## 4. Erreurs trouvées et corrections

| Doc | Erreur | Nature | Correction |
|---|---|---|---|
| 37-menus | table des couleurs `\tC` en 8C28FF60, 36 entrées (T50) | **faux** | le code calcule 0xFFFFFF40 + 8C290020 puis lit `@(r0,r14)` avec r0 = 4 × c : couleurs en 8C290020 + 4 × (c − '0'), neuf couleurs '0'..'8'. Corrigé aux 4 endroits (codes, table des globales, point d'accroche 7, « modifier X ») |
| 30-jeu | slot 64, 8C0475C4 `TObjAction_reset_all_status` noté « prouvé » | **niveau surévalué** | `near` de 4 octets (`tests/mwshc/units/TObjAction_8C043774.cpp` l.1533), absent de `proofs.csv` → « near » |
| 30-jeu | colonne « Octets » de la vtable `TObjAction` : 13 valeurs fausses, colonne non définie | **faux** | définie (distance jusqu'à la fonction suivante : code, pool, bourrage) ; 13 valeurs corrigées (slot 26 : 2124 → 6168) |
| 30-jeu | slots 8, 21, 75, 77, 79 notés « analyse » | sous-évalué | « prouvé » (`proofs.csv`) |
| 36-quetes | `qop_41_switch_call` rangé parmi les opcodes qui lancent un fil | **faux** | il empile pc et saute dans le fil courant ; retiré, avec une note |
| 36-quetes | quatre lanceurs de fil notés « analyse certaine » | sous-évalué | « prouvé » avec leur fichier (`TObjNpcBase.cpp`, `TObjMesBase.cpp`, `TOAttackableCol.cpp`, `TOChatSensor.cpp`, `TWindowSubQuestBoard.cpp`) |
| 35-cartes | dispatch `(*table[op * 2])()` (T39) | imprécis | `(op)` : l'octet lu passe en r4 (`mov r0,r4` en 8C187C5A) |
| 35-cartes | 8C141554 prouvée par `TOTrap.cpp` (T40) | imprécis | par `tests/mwshc/map_objects.cpp` |
| 22-reseau-sous-commandes | zone refusée « sans trace » (T21) | imprécis | trace appelée avant le test de zone dans deux répartiteurs sur trois ; elle est vide |
| 22-reseau-sous-commandes | trace « vide en version de vente : hypothèse » | sous-évalué | `rts ; nop` lu en 8C011EFC : analyse certaine |
| 22-reseau-sous-commandes | « la première entrée qui porte le numéro gagne » | imprécis | vrai pour deux répartiteurs ; 8C037048 prend la première dont le numéro **et** la zone conviennent |
| 22-reseau-sous-commandes | garde « état du lobby » pour 6x6B à 6x71 (T24) | imprécis | 6x71 ne teste que `should_leave_game` |
| 22-reseau-sous-commandes | seul 6x02 indexe sans borne | incomplet | 8C037164 `sub6x03_handler` a le même corps |
| 23-reseau-pile-basse | 650 preuves « par `tests/mwshc/shc/` » (T27) | imprécis | 629 SHC + 21 NETSDK104 (`tests/mwshc/netsdk/`) |
| 32-ennemis | `entity_register` « fin de 145 ctor » (T33) | imprécis | 145 mots citants, dont 93 ctor ; le reste des `*_create` et `*_init` |
| 37-menus | curseur : « saute les lignes inactives (bit 1) » ; confirmation : « sinon son 0x50001 » | imprécis | ne s'arrête que sur une ligne dont le drapeau 1 est posé ; son 0x50001 sauf drapeau d'entrée 0x20 (`tests/mwshc/units/TWindowMenu.cpp`) |
| 40-patch-sh4 | 1 150 vtables « dans `symbols/vtables.csv` » (2 endroits) | imprécis | 1 147 lignes dans le fichier ; 1 150 est la note de `memory-map.csv` |
| 40-patch-sh4 | `game_text` finit en 8C26C140 | imprécis | le délai du dernier `rts` est en 8C26C140 : 8C26BFF0 `TObjCMCheck_update` finit en 8C26C142 |

### Taux par doc (tirages seuls)

| Doc | Tirages | Justes | Imprécis | Faux | Surévalués | Erreurs voisines corrigées |
|---|---:|---:|---:|---:|---:|---:|
| 10-moteur | 7 | 7 | 0 | 0 | 0 | 0 |
| 11-fichiers | 2 | 2 | 0 | 0 | 0 | 0 |
| 12-rendu | 2 | 2 | 0 | 0 | 0 | 0 |
| 13-peripheriques | 2 | 2 | 0 | 0 | 0 | 0 |
| 20-reseau | 2 | 2 | 0 | 0 | 0 | 0 |
| 21-reseau-commandes | 3 | 3 | 0 | 0 | 0 | 0 |
| 22-reseau-sous-commandes | 8 | 6 | 2 | 0 | 0 | 4 |
| 23-reseau-pile-basse | 2 | 1 | 1 | 0 | 0 | 0 |
| 30-jeu | 2 | 2 | 0 | 0 | 0 | 3 |
| 31-joueurs | 2 | 2 | 0 | 0 | 0 | 0 |
| 32-ennemis | 2 | 1 | 1 | 0 | 0 | 0 |
| 33-objets | 2 | 2 | 0 | 0 | 0 | 0 |
| 34-combat | 2 | 2 | 0 | 0 | 0 | 0 |
| 35-cartes | 2 | 0 | 2 | 0 | 0 | 0 |
| 36-quetes | 8 | 8 | 0 | 0 | 0 | 2 |
| 37-menus | 2 | 1 | 0 | 1 | 0 | 5 |
| 40-patch-sh4 | 7 | 7 | 0 | 0 | 0 | 2 |
| 41-patch-recette | 3 | 3 | 0 | 0 | 0 | 0 |
| **total** | 60 | 53 | 6 | 1 | 0 | 16 |

Les erreurs voisines comptent les corrections faites hors des lignes tirées : 4 dans 22, 3 dans 30
(slot 64, colonne « Octets », niveaux sous-évalués), 2 dans 36, 5 dans 37 (les trois autres
emplacements de la table des couleurs, deux lignes de `TWindowMenu`), 2 dans 40.

Lecture : les docs les plus utiles pour patcher (10, 36, 40, 41) n'ont aucune erreur dans leurs tirages.
Les erreurs se concentrent dans les tables longues recopiées par script : 30-jeu §7, 37-menus, 22 §7.
Le seul tirage faux est une adresse de table lue par Ghidra avec une base décalée (8C290020 − 0xC0) :
c'est le piège de patch le plus net du relevé, car écrire en 8C28FF60 ne change aucune couleur.

## 5. Tableau des 60 tirages

| Tirage | Doc, ligne | Affirmation (extrait) | Verdict | Contrôle |
|---|---|---|---|---|
| T01 | 10-moteur l.63 | 8C34D788 `_INIT` Remplit 8C00C000..8C00F400 du mot `0x41474553` ("SEGA", marquage de pile), puis `_INITSCT`, `_INITLI… | juste | octets 8C34D788 : motif 41474553 sur 8C00C000..8C00F400, bsr _INITSCT, _INITLIBH, jsr 8C01BBEC, _FINISHLIBH |
| T02 | 10-moteur l.202 | `main_task` +0x1C ; `TMainTask_render` écrit la sienne en +0x1E (**prouvé**, | juste | `mov.w r0,@(28,r13)` en 8C0337A4 (run_task) et `@(30,r13)` en 8C033834 (render) ; preuve tobject_size.cpp |
| T03 | 10-moteur l.345 | **Prouvé** (`tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp`, `tests/mwshc/tail_calls.cpp`). | juste | octets 8C01C268 (test 8C4792F8, deux appels, run_tasks(8C45CA20)) et 8C01C2A0 (8 octets, jmp) ; enregistrement dans game_system_init |
| T04 | 10-moteur l.369 | - 8C0331C0 `TObject_delete_children` (**prouvé**) : `delete` du premier enfant tant qu'il existe. | juste | boucle `delete` par vtable +8 et r5 = 1 en 8C0331CA ; proofs.csv |
| T05 | 10-moteur l.370 | - 8C033878 `TMainTask_tl_delete_children` (**prouvé**) : vide les neuf couches `tl_00`..`tl_particle` | juste | neuf couches 8C45C984..8C45C9A4 (tl_00..tl_particle), pas 8C45C980 tl_su ; appelants dont display_test_release |
| T06 | 10-moteur l.383 | 8C313BE8 0x118 (35 paires) 8C0E7AB4 `game_mode_offline_init` / 8C0E7F4C `game_mode_offline_release` analyse certaine … | juste | call_init_table/call_release_table(8C313BE8, 0x118) dans build/decomp ; 0x118/8 = 35 |
| T07 | 10-moteur l.385 | 8C334B84 `frontend_mode_table` 0x118 8C1CC33C `frontend_mode_common_init` **prouvé** (`tests/mwshc/units/unit_8C1CC0B… | juste | preuve unit_8C1CC0B0.cpp : call_init_table(frontend_mode_table, 0x118) |
| T08 | 11-fichiers l.179 | (`async_file_reader_flush`) : **prouvé** (`tests/mwshc/units/areas_8C1A8344.cpp`). | juste | areas_8C1A8344.cpp : `while (!TmpBuf_is_free()) async_file_reader_flush();` en mode 0 |
| T09 | 11-fichiers l.211 | 8C140C74 `TObjAfsLoad_ctor` tâche de lecture AFS (0x3C) : archive +0x24, index +0x28, délai de 900 trames **prouvé** … | juste | octets du ctor : taille 60, +0x24, +0x28, mot 0x384 = 900 |
| T10 | 12-rendu l.39 | Lu dans `tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp` (**prouvé**) et | juste | game_system_init : modes 0x31 / 0x2007A / 0x38 selon syCblCheck (NJD_RESOLUTION_VGA = 0x31), njInitTextureBuffer(…, 0x40000) |
| T11 | 12-rendu l.98 | 8C04BECC `TNECFontEORFunction_run_task` travail de police en fin de rendu **prouvé** (`tests/mwshc/units/TNECFontEORF… | juste | proofs.csv et @addr 8C04BECC dans TNECFontEORFunction.cpp |
| T12 | 13-peripheriques l.77 | **Prouvé** : `tests/mwshc/units/unit_8C05F9CC.cpp` (effets, MIDI, volumes) et | juste | les 23 fonctions son/VMU du §3 sont dans proofs.csv avec ces deux fichiers |
| T13 | 13-peripheriques l.152 | échoue plus de 90 trames (**prouvé**, `tests/mwshc/units/game_mode_online.cpp`). | juste | game_mode_online.cpp : `++online_frame_counter > 90` → send_logout_if_connected |
| T14 | 20-reseau l.78 | 8C010934 `TTcpSocket_close` 0x4114 puis 0x4113 prouvé | juste | AT_apiCall 0x4114 puis 0x4113 en 8C010958/8C01096E ; TTcpSocket.cpp |
| T15 | 20-reseau l.85 | 8C010F34 `TUdpSocket_on_recv` rappel UDP prouvé | juste | proofs.csv (TTcpSocket.cpp) ; 18 lignes de la table : toutes prouvées |
| T16 | 21-reseau-commandes l.105 | 17 8C2F3150 19 8C02E2A8 `cmd_19_handler` - redirection : adresse et port dans 8C43B984 et 8C43B988, rouvre le socket … | juste | mot 8C2F3150 = 8C02E2A8, numéro 0x19 ; TProtocol.cpp ; 61 lignes de la table relues, 0 écart |
| T17 | 21-reseau-commandes l.115 | 27 8C2F31C8 88 8C02FD80 `cmd_88_handler` +0xB1CC couleurs des flèches du lobby 8C01BA80 `TLobby_on_player_arrow_color… | juste | mot 8C2F31C8 = 8C02FD80, numéro 0x88 en 8C2F3508, rappel +0xB1CC |
| T18 | 21-reseau-commandes l.120 | 32 8C2F3204 1D 8C02E578 `cmd_1D_handler` - ping : répond 1D prouvé | juste | mot 8C2F3204 = 8C02E578, numéro 0x1D, réponse {1D, 0, 4} |
| T19 | 22-reseau-sous-commandes l.9 | de fonction garde son propre niveau (colonne `confidence` de `build/src/index.csv`) : un code prouvé | juste | légende de niveau (colonne confidence de build/src/index.csv) |
| T20 | 22-reseau-sous-commandes l.63 | +4 forme longue seulement : longueur totale en octets (u32) prouvé (`tests/mwshc/units/TGameProtocol.cpp`) | juste | TGameProtocol.cpp : longueur lue en +4 si taille = 0 |
| T21 | 22-reseau-sous-commandes l.94 | ignorée **sans trace**. Prouvé (`tests/mwshc/units/TGameProtocol.cpp`). | **imprécis** | la trace est appelée avant le test de zone dans deux répartiteurs sur trois ; elle est vide (rts ; nop) |
| T22 | 22-reseau-sous-commandes l.255 | Deux traitants ne sont pas prouvés : 8C19547C `sub6x60_handler` et 8C1ED4DC `sub6x33_handler` | juste | 146 traitants comparés à proofs.csv : seuls 8C19547C et 8C1ED4DC manquent |
| T23 | 22-reseau-sous-commandes l.290 | - Liste des 42 (relevé par recherche de texte dans `build/src/`, niveau analyse certaine) : 6x3E, | juste | 42 lecteurs de dispatching_local_subcommand, même ensemble |
| T24 | 22-reseau-sous-commandes l.296 | Ce qui est vérifié, par qui. Niveau : analyse certaine (lecture de `build/src/` ; relevé par | **imprécis** | garde « état du lobby » : 6x71 ne teste que should_leave_game |
| T25 | 22-reseau-sous-commandes l.309 | borne**. Prouvé (`tests/mwshc/units/subcommand_handlers_8C0370F8.cpp`). | juste | subcommand_handlers_8C0370F8.cpp : index sans borne (6x03 aussi, ajouté) |
| T26 | 22-reseau-sous-commandes l.322 | 8C036C30 `send_subcommand_immediate` 60 non prouvé | juste | gap_8C036B84.cpp : envoi 60 seul |
| T27 | 23-reseau-pile-basse l.88 | - Îlot `build/src/third_party/access_ppp_tcp.c` (8C1F30F8..8C206350) : 657 fonctions, 650 prouvées | **imprécis** | 650 preuves = 629 SHC + 21 NETSDK104 (tests/mwshc/netsdk/) |
| T28 | 23-reseau-pile-basse l.125 | - Choix du pilote : 8C3D5930 `pd_ftp_init` (prouvé, `tests/mwshc/sdksrc/pd_ftp.c`) branche les | juste | pd_ftp.c : switch AT_CardType, 2 → dl_*, 1 → DPD_* |
| T29 | 30-jeu l.319 | 30 +0x080 8C046554 `TObjAction_show_miss_at_sphere` « MISS » sur une sphère 36 prouvé 0 | juste | mot 8C26D23C + 0x80 = 8C046554 ; 36 octets jusqu’à la suivante (voisins faux : voir §4) |
| T30 | 30-jeu l.409 | 8C052350 `entity_find_floor` cherche le polygone de sol sous l'entité (prouvé, `tests/mwshc/units/entity_8C052350.cpp`) | juste | entity_8C052350.cpp |
| T31 | 31-joueurs l.152 | 8C01E920 `TObjPlayer_ctor` ctor depuis les données du personnage (fichier ou lobby) idem (`near`, 28 octets) analyse … | juste | absent de proofs.csv, near de 28 octets (docs/228, docs/233) |
| T32 | 31-joueurs l.275 | 8C1EEC94 `player_phase_major_hit_local_update` fin de motion et 0x800 → `player_phase_dispatch(p, 15, 5)` (idem 8C1EE… | juste | TObjWarpBoss_8C1E7C88.cpp : fin de motion et 0x800 → dispatch(15, 5) |
| T33 | 32-ennemis l.271 | 8C054290 `entity_register` id puis `entity_list_insert` ; fin de 145 ctor prouvé ; probable | **imprécis** | 145 mots citent 8C054290, mais 93 appelants seulement sont des ctor |
| T34 | 32-ennemis l.397 | 8C05A13C `TObjEneDD_update_immobilizing_status` 90 slot 45 ∣ 49 ∣ 48 prouvé ; probable | juste | appels +0xBC, +0xCC, +0xC8 (slots 45, 49, 48) combinés par or |
| T35 | 33-objets l.109 | `sub6x60_handler` n'a pas de ligne dans `symbols/proofs.csv` : analyse certaine | juste | absent de proofs.csv ; build/src/game/units/subcommand_handlers.c |
| T36 | 33-objets l.536 | 8C209F6C `TItemEquipBase_equip` slot 19 : état 2, bonus, activation prouvé `tests/mwshc/units/TItemEquipBase_8C209D30… | juste | TItemEquipBase_8C209D30.cpp, slot 19 |
| T37 | 34-combat l.80 | Niveau : **prouvé** pour 8C1EB4B8 `sub6x46_handler`, 8C1EB5B0 `TObjPlayer_process_attack_hits`, | juste | cinq fonctions dans proofs.csv |
| T38 | 34-combat l.325 | 8C1855CC `send_photon_blast_ready_6x39` prouvé « PB prêt » | juste | proofs.csv |
| T39 | 35-cartes l.312 | `table[op * 2 + 1]` (**prouvé**, `tests/mwshc/units/TSetEvtDestroy.cpp`). Aucun contrôle de borne sur | **imprécis** | le traitant reçoit l’octet op en r4 (`mov r0,r4` en 8C187C5A) ; le doc écrivait `()` |
| T40 | 35-cartes l.586 | `TOTrap_detect_player`, 8C141554 `TOTrap_try_hit` (**prouvé** `tests/mwshc/units/TOTrap.cpp`). | **imprécis** | 8C141554 est prouvée par tests/mwshc/map_objects.cpp, pas TOTrap.cpp |
| T41 | 36-quetes l.88 | 8C16C6F0 `qop_getargs_unnamed` … 8C16CDDC `qop_getargs_WB_1` 19 décodeurs d'arguments (§ 5). prouvé, `tests/mwshc/uni… | juste | 19 décodeurs dans quest_opcodes.cpp |
| T42 | 36-quetes l.90 | 8C172F40 `quest_text_expand_tags` Copie une chaîne du script en développant les balises `<…>` (§ 11). prouvé, `tests/… | juste | quest_opcodes.cpp |
| T43 | 36-quetes l.93 | L'unité `quest_opcodes` couvre 8C16C6F0–8C172F40 et est prouvée entière (`@unit quest_opcodes`, | juste | 400 fonctions prouvées (305 dans quest_opcodes.cpp, 95 dans families_p*.cpp) |
| T44 | 36-quetes l.119 | 8C173F24 `TQuestThreadBoard_ctor` Fil du tableau de quêtes (une seule instance, `quest_thread_board`). prouvé, idem | juste | proofs.csv |
| T45 | 36-quetes l.350 | Prouvé (`tests/mwshc/units/quest_opcodes.cpp`) : | juste | quest_opcodes.cpp |
| T46 | 36-quetes l.380 | Changement d'étage 8C173B54 `TQuestThread_create_floor_handler` `quest_floor_handlers[étage]` (opcodes 95/96) `quest_… | juste | label quest_floor_handlers[étage] ; voisin faux : qop_41_switch_call ne crée pas de fil |
| T47 | 36-quetes l.386 | Capteur de chat 8C26911C `TOChatSensor_check_message` +0x98 `quest_data` analyse certaine | juste | niveau sous-évalué : prouvé par TOChatSensor.cpp (relevé) |
| T48 | 36-quetes l.387 | Tableau de quêtes 8C21E964 `TWindowSubQuestBoard_run_task` `quest_board_entries[i]` + 0x20 (opcode CB) `TQuestThreadB… | juste | niveau sous-évalué : prouvé par TWindowSubQuestBoard.cpp (relevé) |
| T49 | 37-menus l.266 | 8C1579C0 `TWindowMenu_disable_item` couleur 0xFF686868 et drapeau d'entrée 0x10 (refusée : son 0x50006) prouvé | juste | TWindowMenu.cpp : 0xFF686868, drapeau 0x10, son 0x50006 |
| T50 | 37-menus l.475 | Lus par 8C04BD8C `text_parse_escape_codes` en tête de chaîne (prouvé) : | **faux** | la table des couleurs est en 8C290020 (base 0xFFFFFF40 + 8C290020, index 4 × c), 9 couleurs, pas 36 entrées en 8C28FF60 |
| T51 | 40-patch-sh4 l.50 | `docs/15-disc-image.md`. **Analyse certaine** pour les bornes du fichier, **probable** pour la | juste | memory-map.csv ; 8C419060 − 8C010000 = 4 231 264 (docs/15) ; voisin imprécis : fin de game_text |
| T52 | 40-patch-sh4 l.194 | `add #-n,r15` (P1.2, **prouvé** par `tests/mwshc/item_count.cpp`). Les copies de paramètres | juste | docs/45 P1.2 : ordre fr15.., r14..r8, pr, add #-n ; prouvé par item_count.cpp 8C0E76D4 |
| T53 | 40-patch-sh4 l.205 | promotion. Source : `docs/60-varargs.md`, P2.2 (**prouvé** par | juste | docs/45 P2.2 (TObjItemLight_8C1AB88C.cpp) et P2.11 (TTecBarta_8C0B9A94.cpp) ; exemple sprintf relu en 8C0370A0 (trois mots, add #12,r15) |
| T54 | 40-patch-sh4 l.256 | `__ptmf_scall` ; 8C18EC64 `__ptmf_test` teste un triplet non nul. Source : P4.15 (**prouvé** par | juste | docs/45 P4.15 : triplet en r0, __ptmf_scall 8C18EC4C ; runtime_lib.c et TWindowDuelResult.cpp 8C259718 |
| T55 | 40-patch-sh4 l.277 | `mov.l @(disp,pc),rN`. mwshc **n'émet jamais** `mov.w @(disp,pc)` (P1.5, **prouvé**). | juste | docs/45 P1.5 et P1.1 : 0 mov.w @(disp,pc) dans les fonctions prouvées |
| T56 | 40-patch-sh4 l.321 | (P1.24, **prouvé** par `tests/mwshc/units/TObjAction_8C043774.cpp`, 6 168 octets, fragment compris). | juste | octets : 8C048F80 empile fr15, fr14, r14..r9, pr ; 8C04A718 dépile pr, r9..r14, fr14, fr15 en 8C04A76A sans empiler ; 6 168 octets = 8C048F80..8C04A798 |
| T57 | 40-patch-sh4 l.584 | 8C42D92C `player_array` `TObjPlayer *[12]` ; indexé par 8C021EF8 `get_player_by_id` (**prouvé**, `tests/mwshc/player_… | juste | octets 8C021EF8 : 0xFFFF, cmp/ge 12, lit 8C42D92C ; proofs.csv |
| T58 | 41-patch-recette l.151 | (`player_send_unshrink_6x88`, **prouvé** par `tests/mwshc/units/subcommand_handlers_8C03B6B8.cpp`). | juste | proofs.csv : player_send_unshrink_6x88 par subcommand_handlers_8C03B6B8.cpp |
| T59 | 41-patch-recette l.156 | avec la commande en r4 (`jsr @r0 ; mov r11,r4` en 8C0370B4, **prouvé** par | juste | octets 8C0370B4 `jsr @r0 ; mov r11,r4` ; @addr 8C037048 dans TGameProtocol.cpp |
| T60 | 41-patch-recette l.290 | une fonction prouvée sa preuve (`symbols/proofs.csv`), `@flags` et `@compiler` ; `tools/mw_compare.py --diff` pour la… | juste | tools/mw_compare.py --diff rejoué sur l’exemple |

## 6. Fichiers modifiés et contrôle

- Modifiés : `docs/arch/22-reseau-sous-commandes.md`, `docs/arch/23-reseau-pile-basse.md`,
  `docs/arch/30-jeu.md`, `docs/arch/32-ennemis.md`, `docs/arch/35-cartes.md`, `docs/arch/36-quetes.md`,
  `docs/arch/37-menus.md`, `docs/arch/40-patch-sh4.md`. Créé : ce document.
- `docs/arch/README.md` n'est pas touché : la liste des corrections de `symbols/` reste au lot 1.
- `python3 tools/arch_check.py` :

```text
arch_check : 20 fichiers, 5776 adresses (3217 nommees, 28 internes), 1131 chemins, 0 erreur(s), 0 avertissement(s)
```

## 7. Pour le lot 1 et l'intégration (hors de ce lot)

- `symbols/globals.csv` : 8C28FF60 `text_escape_value_table` u32[36] est une base décalée. La preuve
  `tests/mwshc/units/TNECFontEORFunction.cpp` déclare déjà `@sym 8C290020 text_escape_value_table`.
  La table réelle est en 8C290020, u32[9] ('0'..'8'). Après un renommage, 37-menus cite 8C28FF60 en
  quatre endroits, à reporter.
- `symbols/functions.csv` : 8C048F80 `TObjAction_receive_player_attack` a une taille de 4 668. La preuve
  couvre 6 168 octets, jusqu'à 8C04A798, avec la queue 8C04A718.
- `symbols/memory-map.csv` : `game_text` finit en 8C26C140, mais la dernière fonction finit en
  8C26C142. La note dit 1 150 vtables, `vtables.csv` en a 1 147.
- Noms de slots : `tests/mwshc/units/TObjEneBm3FlyNest.cpp` appelle les slots 45, 48 et 49 `is_frozen`,
  `is_paralyzed` et `is_shocked`. 30-jeu §7 et les noms de fonctions de base disent `update_paralysis`,
  `update_freeze` et `update_shock`. Les numéros de slot sont justes ; le sens (paralysie ou gel pour
  45 et 48) reste à trancher par le code des bits d'état.
- Non vérifié : la colonne « Surcharges » de 30-jeu §7 ; les comptes « 11 traitants » et « 80
  traitants » de 22 §7 ; MACH en SHC.

## 8. Auto-contrôle

Chaque correction a été relue contre le code avant d'être écrites : octets, preuve ou
`proofs.csv`. Les 18 valeurs et niveaux de la table de 30-jeu ont été recalculés par script depuis
`symbols/functions.csv` et `symbols/proofs.csv`, puis relus dans le diff. Contre-épreuve sur deux
tirages jugés justes par les copies de l'agent : 2/2 confirmés.
