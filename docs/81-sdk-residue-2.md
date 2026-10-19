# 81 — Zone SDK et îlots : le résidu des `FUN_` (phase 18, US2)

_2026-10-19. Sous-agent US2 de la phase 18. Suite de [16](16-sdk-libraries.md), [39](39-sdk-residue.md),
[61](61-kochise-docs.md), [63](63-islands-integration.md) et [67](67-islands-reading.md). Copie Ghidra :
`build/ghidra-p18-2`. Rien n'a été écrit dans `symbols/` : la sortie est `build/p18-us2/names.csv`
(format de `symbols/sdk-analysis-names.csv`), à fusionner par adresse par l'agent principal._

## 0. Résumé

| Résultat | Valeur |
|---|---|
| `FUN_` à partir de 8C280000 (`symbols/functions.csv` de fin de phase 17) | **500** (la spec en annonce 502 ; l'écart de 2 vient du décompte de `coverage.py`, 723 contre 721 `FUN_` dans le CSV) |
| … nommées par ce chantier (copie Ghidra, après application) | **339** (objectif SC-002 : ≥ 200) ; il en reste 161 |
| Fonctions absentes de l'export, créées et nommées | **12** (8 `mwPly*`/`mwSfdStartSj`, `syDdsSetAppTno`, 3 entrées `dl_*` d'une table de pilote) |
| Noms remplacés (lignes à la main de [39] → nom d'API de R11b) | 4 (`syextchk_*` → `syExtChk*`) |
| Lignes de `names.csv` | **357** : 27 `sdk-island` (générateur), 330 `island-analysis` (lecture), toutes `probable` |
| `named_pct` mesuré sur la copie (contribution d'US2 seule) | 96,4 % → **98,1 %** (DEFAULT 727 → 385 ; 20 019 → 20 031 fonctions) |
| Outil | `tools/match_sdk_libs.py --islands` couvre aussi la zone SDK ; sortie des îlots inchangée ; 30 s au lieu de 15 min |
| Patterns versés dans [45](45-codegen-patterns.md) | P1.15, P1.16, P1.17 (nouveaux) ; P1.11 complété ; 3 lignes d'index |
| Téléchargements | **aucun** |
| Auto-contrôle (20 tirages, graine 2026) | **19/20** conformes, 1 nom trop interprétatif corrigé (§8) |

## 1. Classement des 500 `FUN_`

Méthode (`build/p18-us2/classify*.py`, non versionnés) : pour chaque section des bibliothèques
(R10.1, R11b, SEGA Library 2.00J), la base dans l'image est l'adresse exacte d'un de ses symboles
(`sdk-matches.csv`) moins son déplacement. Une `FUN_` dans `[base ; base + taille)` appartient au
membre. Les références (`jsr` par littéral, `bsr`, `bra`) sont comptées sur toute l'image.

### 1.1 Par raison de non-appariement

| Raison | `FUN_` | Nommées |
|---|---:|---:|
| statique dans la plage d'un symbole d'une section exacte ([45] P1.15) | 320 | 204 |
| statique avant le premier symbole d'une section exacte (P1.15) | 93 | 88 |
| module plus récent que les SDK, ou absent des SDK (code différent) | 63 | 47 |
| faux débuts dans une charge utile recopiée en 8CE08300 (P1.16) | 20 | 0 |
| code du jeu (`__sinit` en 8C28D…) | 3 | 0 |
| fragment sans référence (`njCreateLight`) | 1 | 0 |
| **Total** | **500** | **339** |

Aucune `FUN_` n'est un thunk. Les « versions absentes » sont surtout le pilote LAN `dl 0.35`, le
Kamui 2 récent de 8C3C0E92..8C3C1580, `syExtChk 2.03`, `syDds 1.11` et deux fonctions TCP.

### 1.2 Par famille

| Famille | `FUN_` | Nommées | Exemples |
|---|---:|---:|---|
| modem 1.0311 (C++, `atcom`, `bl`, `v25ter`, `roc_k56`, `line_est`…) | 141 | 51 | `atcom_parse_command`, `bl_add_number`, `dce_sync_init_crc16_table` |
| Shinobi (`vmsphys`, `fm`, `gdctl`, `gdfs`, `mpdrv`, `kdapi`…) | 91 | 88 | `vmsphys_get_fat`, `fm_write_block`, `gdfs_mount_disc` |
| Ninja (mouvement, primitives 2D, caméra) | 72 | 63 | `njmotsrc_linear_motion_f`, `njdrawline2d_strip_tex` |
| Kamui dans Ninja (`interupt`, `kmtex`, `bgplane`, `tactrl`…) | 43 | 30 | `interupt_vblank_in_handler`, `tactrl_init_ta_registers` |
| réseau TCP (`arp`, `ip`, `udp`, `tcpsock`, `tcp_disp`) | 38 | 36 | `ip_reassemble`, `TcpIntervalTimerTaskFunc` |
| pilote LAN `dl 0.35` / `ETD_*` | 38 | 38 | `dl_send_pkt`, `dl_eeprom_read_ethaddr`, `ETD_PciInit` |
| Sofdec / ADX (`sfh_main`, `mwsfd*`, `adx_bau`) | 24 | 20 | `sfh_get_element`, `adx_bau_decode_header` |
| charge utile MAINANA | 20 | 0 | — (P1.16) |
| Kamui 2 (`texsubs`) | 10 | 6 | `texsubs_alloc_entry` |
| Kamui récent (8C3C0E92..8C3C1580) | 10 | 0 | — |
| son `sg_sd` | 5 | 3 | `sdSndMemReadSint32` |
| `syDds` 1.11 (et lanceur MAINANA), `syExtChk` 2.03 | 5 | 4 | `syDdsSetAppDir`, `mainana_launch`, `syExtChkDisableInterrupt` |
| `__sinit` du jeu | 3 | 0 | — |

## 2. Le générateur étendu à la zone SDK (`tools/match_sdk_libs.py`)

Les bibliothèques des trois SDK avaient déjà été appariées à l'octet ([16], [63] §5). Il restait
la comparaison **instruction par instruction** ([45] P1.11), réservée jusqu'ici aux îlots.

- `islands(args, zone=True)` lance les mêmes méthodes sur 8C34D000..8C420000 avec **toutes** les
  bibliothèques Mwerks de R10.1 et de R11b. SEGA Library 2.00J n'est pas prise : c'est une autre
  lignée (Ninja2, Shinobi2), qui n'apportait qu'une ligne en [63].
- `--islands` produit les deux blocs ensemble (îlots puis zone), avec la provenance `sdk-island`.
  Les notes de la zone commencent par « zone SDK ». La sortie des îlots est **identique** (96 lignes,
  vérifié ligne à ligne et par `--check` sur le CSV versionné). Deux exécutions donnent le même fichier.
- Règles propres à la zone (`zone_filter`) : une seule ligne par adresse (`sofdec`/`sofdecfx` et
  `nexgen`/`nexgend` trouvent le même code deux fois) ; adresses de `EXTRA_EXCLUDE` écartées (décision
  `malloc9`/`free9`) ; nom déjà placé par `sdk-matches.csv`, par les îlots ou par une ligne à la main
  ailleurs : écarté. Les étiquettes d'assembleur (`NOTYPE`) ne sont jamais candidates : la relocation
  nommait sinon des mots de données (`syIntLastStack`, `_mp_SemaphoreAddress`).
- `--check` applique maintenant le même masquage que l'écriture : une ligne à la main cache la ligne
  générée à la même adresse. Sans cela, les 116 confirmations de noms existants passaient pour des
  écarts.
- Performance : index des ordres de membres par `(bibliothèque, membre)` et préfiltre sur le
  squelette des **quatre** premiers mots (condition nécessaire de `semantic_compare` quand aucune
  relocation ne touche ces mots). La passe complète prend 30 s (14 min 40 avant l'index).

Résultat : 143 lignes de zone. 116 confirment un nom déjà écrit à la main à la même adresse
(masquées), 4 remplacent les noms descriptifs `syextchk_*` de [39], **23 sont nouvelles**. Les 27
lignes non masquées vont dans `names.csv` :

| Méthode | Lignes | Exemples |
|---|---:|---|
| sémantique (instruction près) | 17 | `ETD_PciInit`, `ETD_G2Read8/16`, `syExtChkDisableInterrupt`, `syDdsSetAppDir`, `mwPlyGetVideoSw` |
| relocation | 5 | `sdSndMemReadSint32` (3 fonctions exactes), `sdSysFlushHostCmd`, `syExtChkInit` (`syHwInit2`) |
| cible de branchement | 5 | `pd_receiver_1st/2nd`, `ETD_G2Write8/16/32` |

```sh
python3 -I tools/match_sdk_libs.py --islands --out build/p18-us2/islands-gen.csv   # 239 lignes
python3 -I tools/match_sdk_libs.py --islands --check                              # après fusion
```

## 3. Lecture (provenance `island-analysis`)

Chaque nom repose sur la lecture du code exporté et, au besoin, du désassemblage. Indices utilisés :

- **membre et position** : la note donne le membre R10.1/R11b et le déplacement (P1.15). Le
  préfixe du nom est celui du membre (`vmsphys_`, `njmotsrc_`, `arp_`, `atcom_`…) ;
- **code jumeau** (22 noms) : code identique (instruction près) ou squelette ≥ 0,83 avec une
  fonction publique d'un autre membre (`njmotsrc_get_spline_kf_data` = `njCnkGetSplineKFdata`) ;
- **tables de données** (111 noms) : tables d'interface lues dans l'image. La table du pilote LAN
  8C3D5AF0 a la disposition de la table `DPD_*` de PPP qui la suit (8C3D5B10 : `driver_info`,
  `access_type`, `release_type`, `send_pkt`, `terminate`, `get_address`), d'où `dl_driver_info`…
  `dl_get_address`. L'aiguillage d'`atcom_parse_command` donne le préfixe de chaque commande AT
  (`!`, `#`, `$`, `%`, `&`, `)`, `*`, `+`, `@`, `\`, `~`). Les tables 8C40CDC0/CDF0/CE18 rangent les
  primitives 2D de Ninja (liste, éventail, bande ; couleur, texture) ;
- **ordre du membre** (3 noms) : `ETD_MadisonInit`, `ETD_DriverInit`, `ETD_CardInit`,
  `ETD_IsCardEnable` et `ETD_G2Read32` suivent l'ordre de `ngos_etd_misc.o` (NexGen R11b) autour des
  fonctions reconnues instruction près ;
- **fonction publique modifiée** (P1.17) : `TcpIntervalTimerTaskFunc` 8C3D7504 (mêmes appels,
  lignes de `dbPrint` décalées de 6 ; appelée par `vs_tcpip_daemon_task`, dont le membre
  `vsyncpro.obj` importe `_TcpIntervalTimerTaskFunc`) et `INI_AllocateBuffer` 8C3D74CC (même
  déplacement, même code à une constante près) ;
- **constantes publiques** : registres du PowerVR (`TA_LIST_INIT` 0x144, `SB_ISTNRM`, `SB_ISTERR`),
  commandes GD-ROM du BIOS (0x10/0x11 lecture, 0x13 TOC, 0x14/0x15 lecture audio, 0x17, 0x22),
  commandes d'EEPROM série 93C46 (`1-10` lecture, `1-01` écriture, `1-11` effacement, `1-00-11`
  autorisation…), polynômes CRC-16 0x8408 et CRC-32 0xEDB88320.

Les codes de commande sans sens établi gardent un nom neutre (`gdctl_req_cmd_1c`, `_24`, `_28`).

## 4. Le pilote LAN `dl 0.35`

8C3DBA34..8C3DD5C0 (38 `FUN_`) n'était pas un module NexGen de R11b mais son prédécesseur. La chaîne
« dl Ver 0.35 Build:Oct 23 2000 » est rendue par l'entrée `driver_info` de la table 8C3D5AF0. Le
module pilote l'adaptateur sur le pont G2 « GAPSPCI » (0xA1001400) : initialisation de la puce
(`ETD_MadisonInit`, `ETD_PciInit`), tampons, interruption externe 5, réception et émission par DMA
G2, test de la carte (codes 0xFFFF00xx), et adresse Ethernet dans les mots 7..9 d'une EEPROM série
pilotée bit à bit (registre 0xA1001750). `network_link_is_up` (8C036410) appelle `ETD_IsCardEnable`.

## 5. Impasses

- **Charge utile MAINANA** (20 `FUN_`, 8C407AF6..8C409AEC) : `mainana_launch` (8C3FFF4E) recopie
  8C407A58..8C40B4FC en 8CE08300 et y saute (P1.16). Ces débuts n'ont pas de sens à leur adresse de
  chargement : à transformer en données (ou en recouvrement à 8CE08300), pas à nommer.
- **Noms des statiques** : aucune variante des SDK (Mwerks, Gnu, Hitachi SYSROF) ne garde les
  symboles locaux. Le SYSROF ne liste que les noms externes et les membres (vérifié sur six
  bibliothèques). SEGA Library 2.00J rend publiques quelques aides de Ninja2 (`_njPushPopMotion`) :
  rôle seulement, jamais repris comme nom.
- **Pas de SDK plus proche** : Shinobi 1.757 (oct. 2000) n'existe dans aucun SDK disponible (R11b
  livre 1.73 de février 2001, 2.00J la lignée 2.20). Ninja 01100114 et modem 1.0311 sont ceux de
  R11b : leurs résidus sont des statiques, pas un problème de version. Aucun autre Katana SDK n'a été
  cherché ni téléchargé.
- **Restent 161 `FUN_`** : modem 90 (pompe de données `roc_k56`/`roc_wa`, `line_est`, `line_mon`,
  `v25ter` : sémantique des registres DSP non documentée) ; charge utile 20 ; Kamui récent 10
  (8C3C0E92..8C3C1580) et allocateur de `fballoc`/`texsubs` 8 ; quatre variantes de `njsprite`
  (8C38BBE0…) ; formats de mipmaps de `kmtex` (4) ; `njFade*`/`njFog*` 8C39EBD4/8C39EC04 (conflit de
  [39], inchangé) ; `sdSndMemWrite*` 8C352DCC/8C352E24 (même code, deux places pour trois noms) ;
  `__sinit` du jeu 3 ; fragments 8C39914C (`njCreateLight`) et 8C37980A (assembleur de `syintisr`).
- **8C353088** : la relocation de `mwlSbFlushCmd` (exact) donne `sdSysFlushHostCmd`, alors que le nom
  CRC `USER_DEFINED` est `sdSysHostCmdBufIsLock`. Même cause probable que les collisions CRC de [39]
  (le CRC ignore le pool). La ligne générée n'est pas appliquée tant que le nom CRC n'est pas
  surchargé (§7).

## 6. Mesure sur la copie Ghidra

`name_functions.py` simulé sur une copie de `symbols/` où `sdk-analysis-names.csv` reçoit
`names.csv` (script modifié pour lire `SIMSYM`, scratchpad) : 355/357 lignes retenues ; deux effets de
bord, deux enveloppes nouvelles (`fm_mem_equal_wrap` 8C3856E0, `atcom_go_off_hook_wrap` 8C3DEEDC) ;
sortie identique sur deux exécutions. Les 2 lignes non retenues : 8C352E7C (le nom CRC est déjà
`sdSndMemWriteUint8`) et 8C353088 (§5).

`ApplyFunctionNames` puis `ExportFunctions` sur `build/ghidra-p18-2` (trois applications successives
au fil du chantier, la dernière avec le `names.csv` final) : 12 fonctions créées ; DEFAULT 727 → 385 ;
`FUN_` à partir de 8C280000 : 500 → 161 ; `named_pct` 96,4 % → 98,1 %. Une nouvelle application du
même fichier ne change plus rien (noms par adresse).

## 7. Points pour l'agent principal

1. Fusionner `build/p18-us2/names.csv` par adresse dans `symbols/sdk-analysis-names.csv`. Les quatre
   lignes à la main `syextchk_init` (8C386F54), `syextchk_finish` (8C387068),
   `syextchk_clear_g2_error` (8C387192) et `syextchk_probe_gaps` (8C3871C6) doivent être **retirées** :
   les lignes `sdk-island` `syExtChkInit`, `syExtChkExit`, `syExtChkClearG2TimeOut`,
   `syExtChkConnectSyncDev` les remplacent (R11b, relocation de `syHwInit2`/`syHwFinish` et
   comparaison instruction par instruction). Après fusion, `match_sdk_libs.py --islands --check`
   doit afficher OK (123 lignes, vérifié sur une copie).
2. Décider 8C353088 : ajouter `sdSysHostCmdBufIsLock -> sdSysFlushHostCmd` à
   `symbols/sdk-crc-overrides.txt` (relocation d'une fonction exacte) ou garder le nom CRC.
3. La règle `island` de `tools/function_bounds.py` verra 9 nouvelles lignes `sdk-island` absentes de
   l'export (`mwPly*`, `mwSfdStartSj`, `syDdsSetAppTno`) ; `ApplyFunctionNames` les crée déjà.
4. Charge utile MAINANA : proposer une règle de données (ou une suppression des 20 débuts) dans
   `function-bounds.csv` ; hors de mon périmètre.
5. Les 3 `__sinit` (8C28D6FC, 8C28DACC, 8C28E270) relèvent des noms du jeu.
6. Ne pas lancer `tools/coverage.py` sans `--no-append` (une ligne ajoutée par erreur pendant ce
   chantier a été retirée ; le fichier est identique au dépôt).

## 8. Auto-contrôle (20 tirages, graine 2026)

`random.Random(2026).sample(lignes de names.csv triées par adresse, 20)`. Chaque nom est relu dans
l'export et, pour quatre d'entre eux, au désassemblage ou contre la bibliothèque.

| Adresse | Nom | Contrôle | Verdict |
|---|---|---|---|
| 8C37E1CA | `mpdrv_store_response_header` | octets d'en-tête Maple en +8..+0xB, ordre inversé si +0x10C4 == 1 ; +0x14 selon le code | conforme |
| 8C39BA04 | `njdrawpolygon2d_put_color_strip` | boucle `n + 1` sommets, couleur `param_1[1]` vers la file 8C58D8B4 | conforme |
| 8C3D74CC | `INI_AllocateBuffer` | même code que R10.1 hors `mov #10` / `#35` (désassemblé des deux côtés) | conforme |
| 8C3DBA34 | `dl_detect_gaps_bridge` | 'GA' / 'PS' en 0xA1001400/02, mot 0x53504147 | conforme |
| 8C3E0E64 | `atcom_cmd_backslash` | lettre 'N' puis nombre → `atcom_set_error_control_mode` ; préfixe `\` dans l'aiguillage | conforme |
| 8C376FC8 | `gdfshn_req_read` | borne le nombre de secteurs, appel +4 de l'interface, état 2 | conforme |
| 8C3859B8 | `fm_write_block` | CRC `fmcalccrc`, table de bits, `syBtFlWrite`, -10 si plein | conforme |
| 8C3DDACE | `bl_add_number` | première entrée ni 'B' ni 'D' → 'D', copie des chiffres, heure | conforme |
| 8C3DEF14 | `atcom_go_off_hook` | `_dp_init_data_pump`, `_li_set_hook(0)`, `_dp_off_hook` | conforme |
| 8C3DCD7C | `dl_eeprom_read_bits` | horloge bit 2, lecture du bit 0 de 0xA1001750, 16 bits | conforme |
| 8C3C7760 | `kmtex_load_small_vq` | deux `kmiCopyToFrameBuffer`, la seconde à +0x800 | conforme |
| 8C3DD3F0 | `dl_configure` | copie de trois mots en 8C5D1A1C, `ETD_DriverInit`, `ETD_CardInit` | conforme |
| 8C3DCC5A | `dl_eeprom_erase` | commande `uVar2 \| 0xE0000000` (1-11 + adresse) | conforme |
| 8C3D4822 | `ip_frag_discard_entry` | parcours de 8C5B9F7C, libération, -1 si liste vide | conforme |
| 8C3DD554 | `ETD_G2Write8` | `syG2Write` d'un octet ; cible d'un `bsr` d'une fonction placée | conforme |
| 8C3CBCC0 | `njcameramotion_set_roll_old` | clé angulaire 8C58D4F0, `njRollCameraInterest`, appelants `*Old` | conforme |
| 8C387068 | `syExtChkExit` | relocation de `syHwFinish` (R11b) vers ce nom | conforme |
| 8C34E4A8 | `mwPlyGetInputSj` | `mov #68,r0 ; rts ; mov.l @(r0,r4),r0` des deux côtés, entre ses voisins | conforme |
| 8C3DE47A | `atcom_cmd_and` | '&T' + chiffre → `_test_command__FUc` | conforme |
| 8C375304 | `gdctl_is_drive_busy` | rend 0 si `gdGdcGetDrvStat() == 1` ; le sens « occupé » de l'état 1 n'est pas établi | **renommé** `gdctl_check_drive_state` |

Verdict : **19/20** conformes ; le vingtième nom interprétait l'état du lecteur sans preuve, il est
remplacé par un nom neutre dans `names.csv`.

## 9. Fichiers

- `build/p18-us2/names.csv` (357 lignes) ; scripts et listes de travail dans `build/p18-us2/`
  (`classify*.py`, `manual.tsv`, `mknames.py`, `islands-gen.csv`), non versionnés ;
- `tools/match_sdk_libs.py` : `--islands` couvre la zone SDK (`islands(zone=True)`, `zone_filter`),
  index des ordres, préfiltre à quatre mots, masquage dans `--check` ;
- `docs/45-codegen-patterns.md` : P1.15, P1.16, P1.17, P1.11 complété, index ;
- ce document.
