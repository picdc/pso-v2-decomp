# 240 — Phase 136, lot 4 : symboles et bornes pour `sdksrc/` (US4)

_Worktree `wt/p136-4`, branche `phase136-4`. 2026-12-11. Brouillon durable :
`../scratch/p136/lot4/` (script `bin/globals_rows.py`, journaux
`rebuildN.log`, essai SHC `arr.c` / `arr.lst`, auto-contrôle `selfcheck.txt`)._

## Bilan

| Mesure | Début (fin de phase 135) | Après (passe 3) |
|---|---:|---:|
| Fonctions décompilées | 20 080 | **20 086** (+6 débuts `sdk_text`) |
| Fonctions de `sdk_text` (dénominateur) | 4 917 | 4 923 |
| `sdk_matched` / `sdk_equiv` / `sdk_src` | 4 756 / 51 / 72 | 4 756 / 51 / 72 (débuts sans étiquette : § 6) |
| Jeu `matched` / unités / `shc_matched` | 13 886 / 1 174 / 1 157 | inchangés |
| Signatures (`typed`) | 19 491 | **19 497** (+6, les débuts nouveaux) |
| Globales | 5 963 lignes | **5 990** (+28, −1 ; 6 renommées) |
| Contradictions / `check_bodies` / `check_globals` / `check_types` | 0 / OK / OK / OK | **0 / OK / OK / OK** |
| Décompilation | 0 échec | 0 échec |
| Auto-contrôle (graine 2026) | — | **20/20** |

Gains : `proof_starts` lit `sdksrc/` ; six débuts de fonction avec nom (trois noms du kit) ; 28 globales
nommées dont 13 par relocation de membre ; six noms du kit à la place de noms d'analyse, dont deux qui étaient
croisés ; `mwply_sfd_work_sizes` tranché (dix globales, essai SHC à l'appui).

## 1. `proof_starts` lit `sdksrc/`

- `tools/function_bounds.py` : `proof_starts()` lit aussi `tests/mwshc/sdksrc/*.c`. Docstring du module et de
  la fonction à jour (règle `proof`).
- Contre-épreuves exclues : nom qui contient `xfail` (`sdksrc/dl_xfail_card.c` ne commence pas par `xfail`)
  ou fichier qui porte `// @expect-fail`. Sans cela, `dl_xfail_card.c` aurait créé un début par sa fausse
  `@addr 8C3DD4A0`.
- Effet immédiat : nul. Les 73 `@addr` de `sdksrc/` (hors contre-épreuve) ont déjà leur début dans
  `functions.csv`. L'outil verra les débuts que les lots 1 à 3 de cette phase étiquetteront.

## 2. Débuts de fonction manquants

Tous relus dans l'image : chacun suit un `rts` + créneau, sans prologue (feuilles), et rien ne les appelle
(aucun `bsr`, `bra` ni mot de pool) : fonctions d'un objet lié entier. Aucune règle de `function_bounds.py`
ne les voit (`pool` et `data` éteintes en `sdk_text`, pas de prologue). Ajoutés par `MANUAL`
(provenance `bounds-fix`, `certain`), noms dans `symbols/sdk-analysis-names.csv`.

| Adresse | Nom | Provenance du nom | Preuve dans l'image |
|---|---|---|---|
| 8C34F32C | `mwPlyGetDispZ` | `sdk-analysis` certain | `mov #124,r0 ; rts ; fmov @(r0,r4),fr0` après le `rts` de `mwPlyGetBrightOfst`. Le membre `mwsfd.obj` (R10.1 Mwerks, R11b Gnu) place `_mwPlyGetDispZ` entre `_mwPlyGetBrightOfst` et `_mwPlySetDispZ`, mêmes 6 octets (0x18 avec bourrage). `mwPlySetDispZ` écrit le même champ +0x7C. |
| 8C387186 | `syExtChkModemCountry` | `sdk-analysis` certain | Rend 8C40CAEC. Membre `sg_exck_` (R11b) : `_syExtChkModemCountry` PSG+0x20A juste après `_syExtChkConnect`, rend DSG+0xC (relocation), mêmes opcodes. |
| 8C38718C | `syExtChkModemSpeed` | `sdk-analysis` certain | Rend 8C40CAE8. Membre : `_syExtChkModemSpeed` PSG+0x210, rend DSG+0x8. |
| 8C3DD424 | `dl_get_stats` | `island-analysis` probable | Copie dans `*arg` les 19 mots de `dl_ctrl+44` par `_quick_mvn` (`r0 = 76`) ; entre `dl_get_config` et `ETD_IsCardEnable`. Nom de travail de la preuve : `fn_8C3DD424`. |
| 8C3FFF36 | `syDds_8C3FFF36` | `island-analysis` probable | Compare l'octet 8C0080FC à 1 puis rend -1 dans les deux cas. Le membre `sgSyDds_` a `syDdsExit` à cette place : autre version, pas de nom du kit. |
| 8C3FFF42 | `syDds_8C3FFF42` | `island-analysis` probable | Même corps que 8C3FFF36. |

**Statiques de `sg_exck`** : déjà dans `functions.csv` avec leurs noms du membre (`syExtChkClearG2TimeOut`
8C387192, `syExtChkConnectSyncDev` 8C3871C6, `syExtChkDisableInterrupt` 8C387268, `syExtChkDisableSyncDev`
8C3872BE, source `ANALYSIS`). Le constat de phase 135 ne tenait plus : rien à ajouter.

`function_bounds.py --check` : OK. Les six lignes sont des `create` (adresses hors de tout corps).

## 3. Noms de travail versés dans `globals.csv`

Base des sections retrouvée par les relocations des membres : la disposition des données du membre se lit
telle quelle dans l'image.

- `mwsfdsub` (libsofdec R10.1/R11b Gnu, `mwsfdsub.obj.elf`) : CSG de l'image en 8C40055C (CSG+0xE0 = la chaîne
  E2011 en 8C40063C ; `initpara` pointe CSG+0 et CSG+0x3C) ; DSG en 8C40B63C (DSG+0, +0x3C, +0x78, +0x9C,
  +0xB8 = 8C40B63C, 8C40B678, 8C40B6B4, 8C40B6D8, 8C40B6F4).
- `sg_exck_` (libshinobi R11b) : DSG en 8C40CAE0 ; les relocations de `_syExtChkInit` et des deux accesseurs
  fixent +0 à +0x10. La suite diffère (l'image range le LAN en +0x14, le membre `ConnectMMBZip`).
- `pd_ftp` (tcp.elf.lib R10.1 Mwerks) : `_pf_type_arp` D+0, `_pf_type_ip` D+2.

| Adresse | Nom | Type | Prov. | Conf. | Établi par |
|---|---|---|---|---|---|
| 8C40055C | `mwg_sfd_mps_trentry` | u32[15] | sdk-reloc | certain | CSG+0x0 ; six relocations `SFD_tr_*` = six pointeurs |
| 8C400598 | `mwg_sfd_mpv_trentry` | u32[15] | sdk-reloc | certain | CSG+0x3C ; trois relocations |
| 8C4005D4 | `mwg_sfd_mps_initpara` | u32[4] | sdk-reloc | certain | CSG+0x78, relocation dans `_mwPlySfdInit` ; pool 8C34F7E0 |
| 8C4005E4 | `mwg_sfd_mpv_initpara` | u32[4] | sdk-reloc | certain | CSG+0x88 ; pool 8C34F7E8 |
| 8C4005F4 | `mwg_ply_mps_trsetup` | u32[9] | sdk-reloc | certain | CSG+0x98 |
| 8C400618 | `mwg_sfd_mpv_trsetup` | u32[9] | sdk-reloc | certain | CSG+0xBC |
| 8C40063C | `mwsfdsub_err_nowork` | char[33] | sdk-reloc | certain | littéral CSG+0xE0, à côté de `_mwply_work_size` dans `_mwPlySfdCreate` |
| 8C405658 | `tcp_disp_dbg_fmt` | u8[15] | analysis | certain | « DEBUG: %s(%d)\n », 6 appels de `dbPrint` ; u8 car `check_globals` refuse le saut de ligne dans un `char[]` |
| 8C405668 | `tcp_disp_file` | char[18] | analysis | certain | « custom\tcp_disp.c », second argument des mêmes appels |
| 8C40567C | `tcp_disp_api_table` | `TcpDispApiFn[56]` | analysis | certain | appelée par `AT_apiCall` ; 56 débuts de fonction puis un mot nul |
| 8C407A58 | `payload_mainana` | u8[15012] | analysis | certain | bloc `payload_mainana` de `memory-map.csv` ; `memcpy` de 0x3AA4 octets par `mainana_launch` |
| 8C40B63C | `mwg_sfd_mps_crepara` | u32[15] | sdk-reloc | certain | DSG+0x0 |
| 8C40B678 | `mwg_sfd_mpv_crepara` | u32[15] | sdk-reloc | certain | DSG+0x3C |
| 8C40B6F4 | `mwply_work_size` | u32 | sdk-reloc | certain | DSG+0xB8 ; pool 8C34F92C |
| 8C40CAE0 | `sygExtChkBuild` | u32 | sdk-reloc | certain | DSG+0x0 ; pointe la chaîne « syExtChk Ver 2.03 » |
| 8C410D50 | `pf_type_arp` | u16 | sdk-reloc | certain | D+0 ; 0x0806 en ordre réseau ; `pd_ftp_init` |
| 8C410D52 | `pf_type_ip` | u16 | sdk-reloc | certain | D+2 ; 0x0800 |
| 8C5328A0 | `mwsfd_wk` | u32 | analysis | probable | tête de la zone de 0x1CC octets (`memset` de `mwPlyInitSfdFx`), début de BSG |
| 8C5386DC à 8C538700 | `mwply_sfd_work_size0` à `9` | s32 | analysis | probable | voir ci-dessous |

**Renommés** (même preuve de disposition, provenance `sdk-reloc certain`, ancien nom dans la note) :

| Adresse | Ancien | Nouveau |
|---|---|---|
| 8C40B6B4 | `mwply_sfd_create_params` | `mwg_sfd_mpvpara` (DSG+0x78, 9 mots) |
| 8C40B6D8 | `mwply_sfd_adxt_para` u32[8] | `mwg_sfd_adxtpara` **u32[7]** (DSG+0x9C ; le 8e mot est `mwply_work_size`) |
| 8C40CAE4 | `syextchk_init_state` | `sygExtChkInitFlg` |
| 8C40CAE8 | `syextchk_modem_region` | `sygExtChkModemSpeed` (bits 0xC0 de l'octet du modem) |
| 8C40CAEC | `syextchk_modem_kind` | `sygExtChkModemCountry` (bits 0..3) |
| 8C40CAF0 | `syextchk_modem_present` | `sygExtChkConnectModem` |

Les noms de travail `region` et `kind` étaient croisés : le membre range les bits 0xC0 dans `ModemSpeed` et le
code des bits 0..3 dans `ModemCountry` (relocations DSG+8 et DSG+0xC de `_syExtChkInit`).

**`mwply_sfd_work_sizes` : tranché, dix globales.** Dans l'image, chaque mot a sa propre entrée de pool
(8C34F904 à 8C34F928, et 8C34FCBC pour le premier). Essai SHC 5.1r13 (`arr.c`) : un tableau à indice constant
passe par une seule base (`mov.l @(4,R4)`, `@(8,R4)`, `@(20,R4)`), quatre scalaires donnent quatre entrées
(P8.3180). Le membre GCC ne tranche pas (mots statiques sans symbole en BSG+0x15B58..0x15B7C, une relocation
chacun, mais GCC fait de même pour un tableau). La ligne u32[10] devient `mwply_sfd_work_size0` à
`mwply_sfd_work_size9` (s32). `size0` remplace le nom de travail `mwply_sfd_work_sizes` de la preuve, pluriel
trompeur pour un scalaire.

**Non versés** :

- `dat_8c405790`, `dat_8c410db0`, `dat_8c5d198c`, `dat_8c5d1994`, `dat_8c5d1a0c` : pas de rôle établi.
- `mwg_sfd_libwk` (BSG+0 du membre, 8C532FD0 dans l'image, pointé par les deux `initpara`) : taille de la
  zone de l'image inconnue (le membre fait 0x15B10, l'image au plus 0x56C4).
- `tcpQueNotAvailByPdCt` (D+4 de `pd_ftp`, 8C410D54) : aucune référence dans l'image.
- `sygExtChk*` au-delà de +0x10 : la disposition de l'image diffère du membre.

`types/globals.h` : `typedef short (*TcpDispApiFn)(void *, void *);` (signature de l'appel de `AT_apiCall`).

## 4. Passes de reconstruction

Trois passes dans le worktree (`tools/rebuild.sh` sous `systemd-inhibit --what=sleep:idle`, sans
`PSO_LOCAL_INPUTS` ni `GHIDRA`, donc Ghidra 12.1.2). Journaux `rebuild1.log` à `rebuild3.log` du brouillon.

- Passe 1 (24 min) : verte. Les six débuts et leurs noms appliqués ; 20 086 fonctions, 0 échec, 0 contradiction.
  md5 de `symbols/` (hors `coverage-history.csv`) `13bee185…`.
- Passe 2 (21 min) : verte. +6 signatures (`signatures.csv`, `analysis-signatures.csv`) des débuts nouveaux.
  md5 `204c4bc7…`.
- Passe 3 (19 min) : verte, **md5 identique à la passe 2 : point fixe** (`204c4bc7…`).
- `build/decomp` : seules lignes de prototype changées, les six fonctions nouvelles ; aucun type de retour
  existant ne bouge. Le reste du diff est l'oscillation connue de TBoss1Dragon et les noms de globales.
- `symbols/coverage-history.csv` restauré (`git show HEAD:`). `README.md` réécrit par `progress.py --readme` :
  à reprendre à l'intégration.

## 5. Patterns (docs/45)

- **P8.3180** : SHC, une entrée de pool par mot voisin = variables distinctes ; un tableau à indice constant
  passe par une seule base.

## 6. Points à trancher

1. **`@sym` des preuves** (fichiers des autres lots, lecture seule ici) : `mwsfdsub.c` garde
   `mwply_sfd_work_sizes`, `mwply_sfd_create_params`, `mwply_sfd_adxt_para[8]` ; `sg_exck.c` garde
   `syextchk_init_state`, `syextchk_modem_region`, `syextchk_modem_kind`, `syextchk_modem_present`, et les
   noms de travail `syextchk_get_modem_kind` / `_region` des accesseurs ; `dl_card.c` garde `fn_8C3DD424`.
   Aucun contrôle ne compare `@sym` à `globals.csv`, donc rien ne casse ; aligner les noms est un choix
   d'intégration.
2. **Étiqueter** les fonctions déjà justes et désormais pourvues d'un début : 8C3DD424 (`dl_card.c`, octets
   identiques) ; 8C3FFF36, 8C3FFF42 (`sydds.c`) et 8C34F32C (`mwsfd.c`) sont compilées « pour la place » ;
   l'étiquette les ferait compter dans `sdk_src` si elles passent. Fichiers des lots 1 et 2.
3. **`mwPlyGetDispZ`** : mêmes 6 octets que le membre ; l'ancrage des fonctions de moins de 8 octets
   (`sdk_library_proofs.py`) pourrait la prouver par la bibliothèque maintenant qu'elle a un début.
4. **Signature de `mwPlyGetDispZ`** : l'analyse lui donne `void (void *)` ; elle rend un flottant en fr0
   (`fmov @(r0,r4),fr0`). Une ligne de signature manuelle serait juste.
5. **Noms à suffixe d'adresse** (`syDds_8C3FFF36`, `syDds_8C3FFF42`) : aucun nom du kit (le membre a
   `syDdsExit`). Gardés comme noms de travail.

## Auto-contrôle (graine 2026)

`bin/selfcheck.py` tire 20 éléments parmi les 46 sorties du lot (6 lignes de bornes, 6 noms, 34 lignes de
`globals.csv` neuves ou renommées) et les relit sur l'image, le dump vierge et les symboles régénérés : début
présent juste après `rts` + créneau avec sa ligne `create`, nom appliqué dans `functions.csv`, valeur
`pso-ram.bin=` de la note égale au dump, mots de pool cités trouvés. Résultat **20/20** (`selfcheck.txt`).

## Plafonds et écarts

- Aucune variante de source, aucun `permute.py`. Un essai SHC (deux fonctions).
- `symbols/` : fichiers de la mission seulement, plus les fichiers régénérés par les passes.

## Fichiers modifiés

- `tools/function_bounds.py` (`proof_starts` lit `sdksrc/`, contre-épreuves exclues ; `MANUAL` +6).
- `symbols/function-bounds.csv` (+6), `symbols/sdk-analysis-names.csv` (+6), `symbols/globals.csv` (+28 lignes,
  6 renommées, 1 retirée), `symbols/types/globals.h` (`TcpDispApiFn`) ; régénérés par les passes : voir § 4.
- `docs/45-codegen-patterns.md` (P8.3180), ce document.
