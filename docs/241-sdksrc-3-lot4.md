# 241 — Phase 137, lot 4 : reste de Shinobi et symboles (US4)

_Worktree `wt/p137-4`, branche `phase137-4`. 2026-12-11. Brouillon durable :
`../scratch/p137/lot4/` (scripts `bin/`, journaux `rebuildN.log`, md5 des passes,
auto-contrôle `selfcheck.txt`, liste `fr0_void.txt`)._

## Bilan

| Mesure | Début | Fin |
|---|---:|---:|
| `near` de la partie A (6 cibles) | 6 | **6** (aucune levée ; écarts inchangés) |
| Globales (`globals.csv`) | 5 991 | **6 000** (+11, −2, 1 renommée et retypée) |
| Noms de travail de `gdfs.c` absents de `globals.csv` | 11 (+ 3 conflits) | **0** |
| Signature de `mwPlyGetDispZ` | `void mwPlyGetDispZ(void * arg1)` | **`f32 mwPlyGetDispZ(void * sfd)`** (`manual`, `certain`) |
| `check_globals` / contradictions / `run_proofs` | OK / 0 / 0 échec | OK / 0 / 0 échec (1 427 fichiers) |
| Auto-contrôle (graine 2026) | — | **20/20** |

Partie A : aucune preuve nouvelle. Les six fonctions restent `near` avec le même écart. Deux constats neufs : le
membre SYSROF `sy_g2_dma_set_prm_` de `Hitachi/shinobi.lib` (R10.1) a la même fin que l'image (P9.1800), et SHC
attribue les cases de pile sans regarder l'ordre ni la portée des déclarations (P9.1801).

Partie B : les onze noms de travail de `gdfs.c` sont versés, les trois conflits tranchés ; les noms de `gdfs.c` et
de `globals.csv` coïncident maintenant tous. La signature de `mwPlyGetDispZ` passe par `MANUAL_SIGNATURES`.

## 1. Partie A : preuves

Mesures par `tools/mw_compare.py` (copie du fichier avec `near` → `@addr`). Aucun fichier de preuve modifié : aucune
forme n'a réduit un écart.

| Adresse | Fonction | Écart | Essais de la phase 137 | Résultat |
|---|---|---:|---|---|
| 8C37AC9C | `syG2DmaSetPrm` | 13 | 12 formes (`return 0` sans `ret`, `h->f48 = ret = 0`, `ret = 0; h->f48 = ret;`, quatre ordres de la fin, avec et sans `ret`) ; versions 5.0r26 à 5.1r11 ; 6 options | 13 au mieux |
| 8C37B2C4 | `syG2Write` | 45 | 10 ordres de déclarations ; 4 formes à locales de bloc par `case` ; 55 sous-ensembles de `register` ; 18 ordres des affectations de tête de cas ; 6 options. Pas de `permute.py` | 45 au mieux |
| 8C386F54 | `syExtChkInit` | 2 | 6 options (`-lang=cpp` compris) | 2 |
| 8C3870E4 | `syextchk_get_device_stat` | 6 | locale `st` par cas (taille fausse) ; 6 options | 6 |
| 8C3871C6 | `syExtChkConnectSyncDev` | 25 | 6 options | 25 |
| 8C3FFEC8 | `syDdsSetAppDir` | 6 | `-optimize=0` avec `register` ; versions ; 11 options ; `register` sur `p`/`s` sans `&i;` ; indices `p[i] = dir[i]` ; `int i = 0` ; `while` ; `&i;` après les boucles ; `*(long *)&i` ; `int i[1]` | 6 |

### 1.1 Hypothèses neuves et ce qu'elles ont donné

- **Témoin du kit pour `syG2DmaSetPrm`** (P9.1800). `tools/sysrof.py` lit `katana-sdk-r10.1/Hitachi/shinobi.lib` :
  le membre `sy_g2_dma_set_prm_` (C_SH du 1999-12-06) fait 152 octets comme l'image et n'en diffère que par deux
  constantes de masque (+0x42, +0x58). Sa fin est celle de l'image : `mov.w 0xFF0F,r1` dans le créneau de
  `mov.l @(20,r4),r0`, `mov #0,r3` tardif partagé par `h->f48 = 0` et le retour. Le compilateur du kit produit
  donc déjà cette fin ; nos SHC (5.0r31 à 5.1r13 : 13 octets ; 5.0r26/28 : 47) avancent `mov #0`. L'écart vient
  de la source ou d'un SHC absent de `tools/external/shc`. Les quatre ordres de la fin et les formes de `ret`
  ne le réduisent pas (13 à 25 octets).
- **Témoin du kit pour `syDdsSetAppDir`**. `Hitachi/sg_syDds.lib`, membre `sgSyDds_` (C_SH du 1999-03-19) :
  `_syDdsSetAppDir` a les mêmes 82 octets que l'image hors déplacement de pool, y compris le rangement de `i`
  suivi de sa relecture. Le kit range donc `i` en pile sans transfert de registre. Hypothèse testée : `register`
  sur `p` et `s` (SHC honore `register`, P9.1730) enverrait `i` en pile. Non : `i` reste en registre (63 octets),
  avec ou sans `-optimize=0`. `*(long *)&i` et `int i[1]` sont pires (56 et 79).
- **Cases de pile de `syG2Write`** (P9.1801). L'image range `g2_adr` en `@r15` et `unit` en `@(4,r15)` ; SHC
  range `unit` en `@r15` et `g2_adr` en `@(8,r15)`. Ni l'ordre des déclarations ni des locales de bloc par `case`
  n'y changent un octet. `register` sur une ou deux variables bouge tout l'objet (370 octets et plus). Seul l'ordre
  des affectations de tête de cas agit (18 ordres : la forme actuelle reste la meilleure). `permute.py` non
  relancé (27 minutes déjà sans gain ; pas d'hypothèse qui lui donne prise).
- **Options non balayées jusqu'ici** sur les trois fichiers : `-lang=cpp` (autorisé puisque le C ne passe pas),
  `-division=peripheral`, `-string=data`, `-rtnext`, `-goptimize` : sans effet ; `-abs16=all` : pire partout.
- **`syextchk_get_device_stat`** : l'image alterne r3/r2 d'un cas à l'autre (r3 r2 r3 r3 r2 r3), comme le membre
  r11b `_syExtChkConnect` (r3 r2 r3 r2 r3). Une locale `st` par cas change la taille (148 octets d'écart).

### 1.2 Plafonds

Variantes écrites : `syDdsSetAppDir` 12, `syG2DmaSetPrm` 12, `syG2Write` 4 (plus les balayages ci-dessous),
`syextchk_get_device_stat` 1. Balayages de script : déclarations 10, ordres 18, `register` 55, options et
versions environ 60 compilations. Aucun `permute.py`. Aucun plafond dépassé.

## 2. Partie B : symboles

### 2.1 Disposition des statiques de gdfs (P8.3200)

Le membre `gdfs_.obj.elf` (libshinobi R11b Gnu) a une section `DSG` de 0xC octets et une `BSG` de 0x60 octets,
sans aucun symbole. Ses mots de pool portent des relocations `R_SH_DIR32` contre la section, l'addend rangé dans le
mot (`bin/memrel.py`). Les fonctions qui portent ces relocations et l'ordre des entrées se retrouvent dans l'image :

- `DSG` = 8C40C8D0 : +0 `gdfs_wk` (19 relocations, 11 fonctions), +4 et +8 les deux poignées déjà nommées.
- `BSG` = 8C576770, 0x60 octets jusqu'à `pdgKbdData` 8C5767D0 : +0x0, +0x20, +0x38, +0x3C à +0x44 (`_gdFsGetStatG`,
  même ordre inverse des trois pools que l'image 8C375684..8C37568C), +0x48 à +0x58 (`_gdFsDaPlayG`,
  `_gdFsDaPlaySctG`, `_gdFsDaReleaseG`), +0x5C (`_gdFsDaPauseG`, `_gdFsDaReleaseG`).

Le membre est d'une autre version (le montage de l'image, `gdfs_mount_disc`, est dans `_gdFsReadWG` du membre) ;
la disposition est la même. Les noms sont des noms de travail (provenance `analysis`) : le kit n'en donne aucun.

### 2.2 Lignes versées (`symbols/globals.csv`)

Script `bin/globals_rows.py` (réapplicable, avec assertions sur les anciennes lignes). Chaque note cite
`pso-ram.bin=0x…`, les mots de pool de l'image et la place dans le membre.

| Adresse | Nom | Type | Conf. | Établi par |
|---|---|---|---|---|
| 8C40C8D0 | `gdfs_wk` | `void *` | certain | DSG+0 ; pools de 15 fonctions de gdfs ; pointe 8C443520 dans le dump |
| 8C576770 | `gdfs_gdc_info` | u8[32] | certain | BSG+0 ; pool 8C3758D4 ; `getver` y écrit « GDC Version 1.10 1999-03-31 » puis des octets non nuls (d'où u8 et non `char[]`) |
| 8C576790 | `gdfs_dds` | `GdfsDds` | certain | BSG+0x20 ; pool 8C375A50 ; structure neuve de `types/globals.h` (0x18 octets) |
| 8C5767A8 | `gdfs_dds_ptr` | `GdfsDds *` | certain | BSG+0x38 ; pools 8C375A4C, 8C375DDC, 8C376344 ; vaut 8C576790 |
| 8C5767AC | `gdfs_subq_a` | s32 | probable | BSG+0x3C ; pool 8C37568C ; 1er argument de `getsubq` |
| 8C5767B0 | `gdfs_subq_b` | s32 | probable | BSG+0x40 ; pool 8C375688 |
| 8C5767B4 | `gdfs_subq_c` | s32 | probable | BSG+0x44 ; pool 8C375684 |
| 8C5767BC | `gdfs_da_play_st` | s32 | certain | BSG+0x4C ; **renommée** (ancienne `gdfs_da_play_args` u32[3]) |
| 8C5767C0 | `gdfs_da_play_end` | s32 | certain | BSG+0x50 ; pools 8C37635C, 8C376454, 8C376684 |
| 8C5767C4 | `gdfs_da_play_rep` | s32 | certain | BSG+0x54 ; pools 8C376360, 8C376458, 8C376680 |
| 8C5767C8 | `gdfs_da_sub1` | s32 | probable | BSG+0x58 ; adresse passée en `fid` ; pools 8C376364, 8C37645C, 8C376678 |
| 8C5767CC | `gdfs_da_sub2` | s32 | probable | BSG+0x5C ; pools 8C376584, 8C376674 |

**Conflits tranchés** :

- `gdfs_app_dir_byte_d` 8C576792 (s16) est le champ `tno` de `gdfs_dds` ; `gdfs_mount_flag` 8C576794 (s16) est son
  champ `fad` (un mot, remis à 0 puis rempli par `gdFsGetDirInfoG`). Les deux lignes sont **retirées** ; la ligne
  `gdfs_dds` les couvre.
- `gdfs_da_play_args` u32[3] 8C5767BC : chaque mot a sa propre entrée de pool dans les trois fonctions (P8.3180) :
  trois globales. La ligne devient `gdfs_da_play_st` (s32) ; `gdfs_da_play_end` et `gdfs_da_play_rep` s'ajoutent.

`types/globals.h` : `typedef struct GdfsDds { s16 flag; s16 tno; s32 fad; u8 name[16]; } // size 0x18`. `name`
en u8 : `check_globals` exige d'un `char[N]` une chaîne de N−1 caractères, le dump n'a que des zéros.

**Table pour l'intégration (`gdfs.c`, lot 2)** : les `@sym` de `gdfs.c` portent déjà les noms versés, rien à
aligner.

| Adresse | Nom de `gdfs.c` | Nom versé | Ancienne ligne de `globals.csv` |
|---|---|---|---|
| 8C40C8D0 | `gdfs_wk` | `gdfs_wk` | — |
| 8C576770 | `gdfs_gdc_info` | `gdfs_gdc_info` | — |
| 8C576790 | `gdfs_dds` | `gdfs_dds` | — (8C576792 `gdfs_app_dir_byte_d` et 8C576794 `gdfs_mount_flag` retirées) |
| 8C5767A8 | `gdfs_dds_ptr` | `gdfs_dds_ptr` | — |
| 8C5767AC / B0 / B4 | `gdfs_subq_a` / `_b` / `_c` | mêmes | — |
| 8C5767B8 | `gdfs_da_play_mode` | `gdfs_da_play_mode` | inchangée |
| 8C5767BC | `gdfs_da_play_st` | `gdfs_da_play_st` | `gdfs_da_play_args` u32[3] |
| 8C5767C0 / C4 | `gdfs_da_play_end` / `_rep` | mêmes | dans `gdfs_da_play_args` |
| 8C5767C8 / CC | `gdfs_da_sub1` / `_sub2` | mêmes | — |
| 8C40C8D4 / D8 | `gdfs_vsync_chain_handle` / `gdfs_chain_handle` | inchangés | déjà présentes |

Si le lot 2 renomme un `@sym`, garder le nom de `globals.csv` ou me le signaler.

### 2.3 `sg_exck.c` et `syg2.c`

Tous les `@sym` et `extern` de ces deux fichiers (et de `sydds.c`) ont déjà leur ligne dans `globals.csv` ou
`functions.csv` (`sygG2WrkPtr`, `sygExtChk*`, `syextchk_lan_present`, `syextchk_sync_dev1..3_present`,
`payload_mainana`). Rien à verser.

Constat pour plus tard (non versé, voir § 4) : 8C3870E4 `syextchk_get_device_stat` est la fonction du kit
`syExtChkConnect` d'une autre version. Même place dans l'objet (après `syExtChkExit`, avant
`syExtChkModemCountry`, comme `_syExtChkConnect` PSG+0x180 du membre r11b), mêmes codes de retour (−2 si non
initialisé, 0 présent, −1 absent), même test de `sygExtChkInitFlg`. Les cas diffèrent : membre 1 modem, 2 MMBZip,
3 MMBUSB, 4 LAN ; image 1 modem, 5 `syextchk_lan_present` (identifiant 0x12), 2 à 4 les trois périphériques
synchrones (0xA1000400, 0xA1000800, 0xA1001400). Le jeu appelle le cas 4 pour `lan_adapter_present` : 0xA1001400
répond « GAPS » (adaptateur haut débit). Le renommage toucherait `tests/mwshc/units/str_0.cpp` (`@sym`) et
`sg_exck.c` : hors de mon lot.

### 2.4 Signature de `mwPlyGetDispZ` (P8.3201)

- Pourquoi l'analyse se trompe : `infer_signatures` ne suit que `r0` ; `mov #124,r0 ; rts ; fmov @(r0,r4),fr0`
  donne « retour void ». La preuve `float mwPlyGetDispZ(MWSFD *sfd)` (`@addr 8C34F32C` de `mwsfd.c`) ne remonte pas :
  `tools/proof_signatures.py` ne lit que les `.cpp` de `tests/mwshc/` et `units/`, pas les `.c` SHC.
- Mécanisme existant : `MANUAL_SIGNATURES` de `tools/gen_types.py` (méthodes et fonctions à prototype établi à la
  main, prioritaires sur `analysis-signatures.csv`). Ligne ajoutée : `f32 mwPlyGetDispZ(void * sfd)`, `manual`,
  `certain`. `signatures.csv` la porte dès la passe 1 ; `gen_types --check` identique.
- Même défaut ailleurs (`bin/fr0_void.py` sur `signatures.csv`) : `ADXAMP_GetFrmLen` 8C35CEA6 et
  `ADXAMP_GetFrmPrd` 8C35CEB2 (`fmov @(r0,r4),fr0` dans le créneau), `wave_difftime` 8C239F2A (`fmov fr4,fr0`).
  Non corrigés (hors mission) : voir § 4.

### 2.5 Passes de reconstruction

`tools/rebuild.sh` sous `systemd-inhibit`, sans `PSO_LOCAL_INPUTS` ni `GHIDRA` (Ghidra 12.1.2). Journaux
`rebuild1.log` à `rebuild3.log`, md5 de `symbols/` (hors `coverage-history.csv`) dans `md5-passN.txt`.

- Passe 1 : verte (20 087 fonctions, 0 échec, 0 contradiction, `check_types`, `check_bodies`, `sdk_equiv` OK).
  `signatures.csv` porte `f32 mwPlyGetDispZ(void * sfd)` ; `build/decomp` : seul prototype changé,
  `f32 mwPlyGetDispZ(void *sfd)` qui rend `*(f32 *)(sfd + 0x7c)` ; les accès de gdfs prennent les noms versés.
  md5 `cf02cc19…`.
- Passe 2 : verte. Seul changement : `analysis-signatures.csv` perd la ligne `void mwPlyGetDispZ` (déjà signée
  à la main). md5 `0460abe2…`. `build/decomp/8C06xxxx.c` : oscillation connue de TBoss1Dragon.
- Passe 3 : verte, 0 contradiction, **md5 identique à la passe 2 (`0460abe2…`) : point fixe**.
- Après la passe 2 : `check_proofs_symbols.py --check` 0 contradiction, `check_globals` OK, `tools/run_proofs.sh`
  1 427 fichiers, 0 échec.
- `symbols/coverage-history.csv` et `README.md` touchés par les passes : à ne pas reprendre.

## 3. Patterns (docs/45)

- **P9.1800** : membre SYSROF du kit (Hitachi R10.1) comme témoin d'une `near` SHC.
- **P9.1801** : ni l'ordre des déclarations, ni la portée de bloc, ni `register` sur une autre locale ne déplacent
  les cases de pile SHC.
- **P8.3200** : statiques sans symbole d'un membre GNU : l'addend rangé dans le mot de pool donne la disposition.
- **P8.3201** : retour flottant en `fr0` dans le créneau du `rts` : `infer_signatures` rend `void`.

## 4. Points à trancher

1. **`syExtChkConnect`** pour 8C3870E4 (§ 2.3) : nom du kit par la place et le rôle (`sdk-analysis` probable). Il
   faut changer `sdk-analysis-names.csv`, `str_0.cpp` (`@sym`) et `sg_exck.c` ensemble.
2. **Trois autres retours flottants** (§ 2.4) : trois lignes `MANUAL_SIGNATURES` de plus, ou mieux une règle
   d'`infer_signatures` (écriture de `fr0` dans le créneau d'un `rts` → retour `f32`).
3. **`proof_signatures.py` et les `.c` SHC** : lire `tests/mwshc/sdksrc/` donnerait les prototypes prouvés des
   fonctions SDK, mais avec les types des sources (`MWSFD *`, `Sint32`…) qu'il faudrait traduire. Chantier d'outil.
4. **`gdfs_subq_*` et `gdfs_da_sub*`** : noms de travail de `gdfs.c`, rôle exact non établi (`probable`).

## Auto-contrôle (graine 2026)

`bin/selfcheck.py` réunit 50 faits vérifiables des sorties du lot (valeur du dump citée par chaque note neuve, chaque
mot de pool cité contient l'adresse, chaque place `DSG`/`BSG` citée porte une relocation du membre, lignes retirées
absentes, signature régénérée, créneau `fmov @(r0,r4),fr0` de 8C34F330) et en tire 20. Résultat **20/20**
(`selfcheck.txt`).

## Fichiers modifiés

- `symbols/globals.csv` (+11, −2, 1 renommée), `symbols/types/globals.h` (`GdfsDds`).
- `tools/gen_types.py` (une ligne `MANUAL_SIGNATURES`).
- `docs/45-codegen-patterns.md` (P8.3200, P8.3201, P9.1800, P9.1801 et leurs lignes d'index), ce document.
- Régénérés par les passes : voir § 2.5.
- Aucun fichier de `tests/mwshc/` modifié.
