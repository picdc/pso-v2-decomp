# 241 — Phase 137, lot 2 (US2) : objet gdfs, reprise des `near`

_Chantier de `specs/136-sdksrc-3/` (US2). Worktree `phase137-2`. 2026-12-11. Brouillon durable :
`pso/scratch/p137/lot2/` (formes dans `formes/`, scripts dans `scripts/`, copie de ce document). Base :
docs/240-sdksrc-2-lot2.md (phase 136)._

## Bilan

- **Cibles** : 9 `near` de `tests/mwshc/sdksrc/gdfs.c` (objet gdfs 8C375450-8C3767BB, SHC 5.1r13,
  `-fpu=single -macsave=0`).
- **Priorité tenue** : `gdfs_mount_disc` fait maintenant **818 octets** (794 avant) et laisse le même reste de pool
  que l'image dans `gdFsInitG` : `gdFsInitG` garde 276 octets et l'objet finit à 8C3767BC, comme l'image. Écart de
  mount : 760 → 706 octets.
- **2 cibles passent** (`@addr`) : `gdfs_server_handler` 8C375798 et `gdFsExecServerG` 8C37608E. `sdk_src`
  attendu : **+2** (gdfs : 7 `@addr` sur 14 étiquettes). `gdFsLoadDirG` est aussi à la bonne taille (260) grâce à
  deux copies locales avant `gdFsGetDirEnt` (P9.1765) : `gdFsSetDirG` (hors cibles) revient à 128 et tous les
  `bsr`/`bra` de l'aval sont justes.
- **Gains d'écart** (`mw_compare.py`) : mount 760 → 706, `gdFsInitG` 26 → 24, `gdFsReinitG` 18 → 16,
  `gdFsLoadDirG` 75 → 15, `gdFsOpenG` 10 → 7, `gdFsOpenRangeG` 10 → 7, `gdFsGetStatG` 180 → 179 ; deux passages.
- **`gdFsGetStatG`** : l'ordre d'écriture inversé est réexaminé : forme ordinaire, gardée (P9.1764).
- **Patterns de docs/45** : P9.1760 à P9.1765 (six lignes d'index rapide).
- **Noms de travail absents de `symbols/globals.csv`** : liste plus bas (pour le lot 4 ; `symbols/` non touché).
- **Contrôles** : `tools/run_proofs.sh tests/mwshc/sdksrc/gdfs.c` : 5/5 ; tout le dépôt : 1 427 fichiers, 0 échec ;
  `check_proofs_symbols.py --check` : 0 contradiction. Aucun début de fonction nouveau (les deux adresses sont dans
  `functions.csv`).

## Tableau par fonction

Écarts : `mw_compare.py` sur une copie où les `near` deviennent `@addr` (autres `@addr` gardées), comme la mesure de
`permute.py`. Tailles : `lay.py` (ici / image).

| Adresse | Fonction | Taille | Écart 136 → 137 | Phase 137 |
|---|---|---|---:|---|
| 8C3754A2 | `gdFsGetStatG` | 670 / 670 | 180 → 179 | ordre de l'image : 672 octets (453) ; ordre inverse gardé (P9.1764) ; `hn = 0` sous cinq types, `?:`, `if` inversé : sans effet |
| 8C375798 | `gdfs_server_handler` | 32 / 32 | 1 → **0** | **passe** (`@addr`) : `bra` juste une fois mount et LoadDirG à la bonne taille |
| 8C3757CE | `gdfs_mount_disc` | 818 / 818 | 760 → 706 | taille et reste de pool justes (P9.1762) ; reste : trame 40 contre 32, invariants de l'entrée, sorties en deux étapes (P9.1763), registres |
| 8C375B06 | `gdFsInitG` | 276 / 276 | 26 → 24 | `bra` et `bsr` justes ; reste : `mov r13,r5` placé plus tôt dans l'image (deux sites) |
| 8C375C1A | `gdFsReinitG` | 248 / 248 | 18 → 16 | idem (`i = 0` et `mov r13,r5` plus tôt dans l'image) |
| 8C375D74 | `gdFsLoadDirG` | 260 / 260 | 75 → 15 | `buf = gdfs_wk->sctbuf; d = dir;` avant l'appel (P9.1765) ; reste : ordre de deux adresses du pool, r2/r3, `mov r12,r5` |
| 8C375FA2 | `gdFsOpenG` | 120 / 120 | 10 → 7 | `bsr` juste ; reste r2/r3 échangés |
| 8C376030 | `gdFsOpenRangeG` | 94 / 94 | 10 → 7 | idem ; 4 formes de boucle (pointeur incrémenté en fin de corps, index, init dans le `for`, `!used`) sans gain |
| 8C37608E | `gdFsExecServerG` | 36 / 36 | 2 → **0** | **passe** (`@addr`) |

## `gdfs_mount_disc`

### Forme retenue

Pointeurs locaux au niveau de la fonction (`register Sint32 *disc = &drv[1]; char *info = gdfs_gdc_info;
char *v12 = &info[12]; char *v14 = &info[14];`), copies locales `dcf = gdfs_wk->dcf;` avant `dcf->init()` et
`dcf->drvstat(p)` avec `p = drv;`, structure DDS lue par pointeur (P9.1760), `if (ret != 0) goto e29;` avec le test
`-29`/`drv[0] == 6` en queue, `dinfo` et `s` en portée de bloc. Toutes ces formes sont ordinaires (copies dans des
locales, `register`, portées). Pas de pragma, pas de `volatile` ajouté, sens inchangé (relu ligne à ligne contre la
forme de la phase 136).

Chemin : `permute.py` (24 min, 54 058 essais, 737 → 694 depuis la forme `c1.f`) a trouvé une forme à 818 octets et
fin d'objet juste, mais pleine de temporaires `_tN`. Réduction automatique (`reduce.py`, 21 blocs de différence,
11 gardés), puis à la main (`cl.py`, 24 combinaisons) : il ne faut que `dcf` (deux fois), `p = drv` et `register`
sur `disc`. Sans `register` : 824 octets ; sans `p` : 820 ; avec une copie de `imask` en plus : 818 aussi.

### Lecture de l'image bloc par bloc (ce qui reste)

1. **Entrée** (trame de 32 octets ; ici 40) : avant le `ldc sr` de `set_imask(15)`, l'image range en pile
   `&drv[1]` (@0), `&info[15]` (@4), `&info[12]` (@8), `imask` (@12), `&info[14]` (@16) ; elle garde `info` dans r9,
   0 dans r13 et `err` dans r10. `drv[0]` est lu en direct (`mov.l @(24,r15)`), `drv[1]` par le pointeur.
2. **Chaînes** : `syChainAddHandler` gardé dans r12 pour les deux appels, `mov.w 0x900,r8 ; jsr @r12 ; mov r8,r4`.
3. **Sorties d'erreur** à deux étapes (`bra L ; mov #-N,r5` puis `L: bra fin ; mov r5,r4`), retours de variable par
   `mov r11,r4`, succès par `mov r13,r4` (P9.1763).
4. **Pools** : `mov.w 0x8C,r12` puis `add #-8,r12` pour 0x84 ; 150 dans r11 réutilisé pour `fad + 150`.

### Essais (taille de mount / écart `lay.py` sur la fonction seule)

| Forme | Taille | Écart | Remarque |
|---|---:|---:|---|
| base (phase 136) | 794 | 708 | sorties par site, `goto end` |
| portée de bloc pour `drv`, `dinfo` | 794 | 708 | trame 20 |
| structure DDS (P9.1760) | 784 | 700 | zone DDS identique à l'image |
| pointeurs locaux (`mkp.py`, `mkp2.py`, 384 combinaisons) | 816-836 | 685-703 | meilleure `c1.f` : 818 mais `gdFsInitG` 280, fin 8C3767B8 |
| boucles `do`/`for`/`while` à `break` | 828-866 | 649-730 | sortent aussi constantes et adresses (P9.1761) |
| `register` (256 combinaisons) | 790-820 | 674 au mieux | |
| aide `#pragma inline` (`m8.f`, `m20f.f`) | 804-806 | 708-713 | retours `mov #-N,r4` direct |
| aide `gdfs_digit(&info[k])` | 816-818 | 699-714 | non mise en ligne : fonction en plus dans l'objet, refusée |
| `-size` | 806 | 535 | `gdFsGetStatG` 194 : rejeté |
| `permute.py` depuis la base (3 min) | 818 | 648 | `gdFsInitG` 280 |
| `permute.py` depuis `c1.f` (24 min) | 818 | 642 | fin juste ; temporaires `_tN` |
| **retenue** (`cw_nod.f`) | **818** | **650** | fin juste, `gdFsInitG` 276 (25) |

### Relecture du `permute.py` de la phase 136 (675)

Le résultat ajoute un pointeur `_t804 = drv` et met en cache `curdir` dans des temporaires. Aucun changement de sens
relevé, mais il ne réglait pas la taille : non retenu. Les deux `permute.py` de la phase 137 retrouvent la même idée
(`_t177 = drv;`, puis `_t389 = drv;` passé à `drvstat`) : c'est elle, réduite à `p = drv;`, qui place le pool.

## Noms de travail absents de `symbols/globals.csv`

Les statiques de gdfs n'ont pas de nom dans le membre r11b `gdfs_.obj` (seuls `_gdgFsBuild`, `_gdg_fs_def_tmode`,
`_gdg_fs_lif_tbl`, `_gdg_fs_pvd` y sont nommés) : ce sont des noms de rôle. Disposition lue dans les relocations du
membre r11b (`.relaPSG`, valeur en place) : DSG de 12 octets (+0, +4, +8) et BSG de 0x60 octets (+0x00, +0x20,
+0x38, +0x3C, +0x40, +0x44, +0x48 à +0x5C), base BSG 8C576770 et DSG 8C40C8D0 (`@sym` de `gdfs.c`, recoupées par les
lignes déjà présentes). Valeurs : `dumps/pso-ram.bin` (code vierge).

| Adresse | Nom | Taille | Type | Preuve |
|---|---|---:|---|---|
| 8C40C8D0 | `gdfs_wk` | 4 | `GDFS_WK *` | DSG+0 ; écrit par `gdFsInitG` (`gdfs_wk = work`), remis à 0 par `gdFsFinishG`, lu par toutes les fonctions ; pso-ram.bin=0x8C443520 |
| 8C576770 | `gdfs_gdc_info` | 32 | `char[32]` | BSG+0 ; tampon de `dcf->getver()` dans `gdfs_mount_disc`, octets 12/14/15 lus ; pso-ram.bin=« GDC Version 1.10 1999-03-31 » |
| 8C576790 | `gdfs_dds` | 24 | struct (`Sint16 flag ; Sint16 tno ; Sint32 fad ; char name[16]`) | BSG+0x20 ; rempli par `gdfs_mount_disc` depuis 0x8C0080F0 ; pso-ram.bin=0x0020 (flag) |
| 8C5767A8 | `gdfs_dds_ptr` | 4 | `GDFS_DDS *` | BSG+0x38 ; `= &gdfs_dds` dans `gdfs_mount_disc`, lu par `gdFsLoadDirG` ; pso-ram.bin=0x8C576790 |
| 8C5767AC | `gdfs_subq_a` | 4 | `Sint32` | BSG+0x3C ; 1er argument de `dcf->getsubq()` dans `gdFsGetStatG` ; pso-ram.bin=0 |
| 8C5767B0 | `gdfs_subq_b` | 4 | `Sint32` | BSG+0x40 ; 2e argument de `getsubq()` ; pso-ram.bin=0 |
| 8C5767B4 | `gdfs_subq_c` | 4 | `Sint32` | BSG+0x44 ; 4e argument de `getsubq()` ; pso-ram.bin=0 |
| 8C5767C8 | `gdfs_da_sub1` | 4 | `Sint32` | BSG+0x58 ; `fid = &gdfs_da_sub1` dans `gdFsDaPlayG`, `gdFsDaPlaySctG`, `gdFsDaReleaseG` ; comparé dans `gdFsDaReleaseG` ; pso-ram.bin=0 |
| 8C5767CC | `gdfs_da_sub2` | 4 | `Sint32` | BSG+0x5C ; `fid = &gdfs_da_sub2` dans `gdFsDaStopG`, `gdFsDaPauseG` ; pso-ram.bin=0 |

Conflits avec des lignes existantes (à trancher par le lot 4) :

- 8C576792 `gdfs_app_dir_byte_d` (s16) et 8C576794 `gdfs_mount_flag` (s16) sont les champs `tno` et `fad` de
  `gdfs_dds` ; `fad` est un `Sint32`, pas un `s16`.
- 8C5767BC `gdfs_da_play_args` (`u32[3]`) couvre `gdfs_da_play_st`, `gdfs_da_play_end`, `gdfs_da_play_rep`
  (8C5767BC, C0, C4) de `gdfs.c`. L'image charge trois littéraux distincts (8C5767BC, C0, C4) dans
  `gdFsDaReleaseG`, comme le membre r11b (trois relocations BSG+0x4C/+0x50/+0x54 de chacune) : trois variables.
- 8C40C8D4 `gdfs_vsync_chain_handle`, 8C40C8D8 `gdfs_chain_handle`, 8C5767B8 `gdfs_da_play_mode`, 8C403CE8
  `gdg_fs_pvd`, 8C403CEC `gdg_fs_def_tmode` : déjà présents, mêmes noms.

## Impasses et plafonds

- **`gdfs_mount_disc`** : environ 100 variantes écrites (plafond atteint) ; balayages de script comptés à part :
  `register` 2 × 128, `mkp.py` 256, `mkp2.py` 128, `tr.py` 16, `reduce.py` 21 et 11, `cl.py` 24 ; `permute.py`
  27 minutes (3 + 24 ; plafond 30). Écartés : boucles à `break` (P9.1761), aide `#pragma inline` (P9.1763),
  statiques au lieu d'`extern`, options (`-size`, `-debug`, `-rtnext`, `-pic`, `-abs16`, `-cpu=sh3`, `-loop`,
  `-inline`), versions 5.0r26 à 5.1r11 (5.0r10 : 776 octets).
- **`gdFsLoadDirG`** : 8 formes à la main sans gain, puis `permute.py` 15 min (75 → 15) réduit à deux copies (4 combinaisons) ; une seconde passe de 14 min (avec `gdFsOpenG` et `gdFsOpenRangeG` en parallèle) a été arrêtée à la remise, sans résultat lu.
- **`gdFsGetStatG`** : 8 formes (ordre, `hn = 0` sous cinq types, `?:`, `if` inversé) : sans gain.
- **`gdFsSetDirG`** (8C375E7E, hors cibles, sans étiquette) : 128 octets maintenant ; écart de registres de la
  boucle (r8/r9 contre r11/r12), non travaillé.

## Points à trancher

1. **Forme retenue de mount** : `register` sur un pointeur et deux copies `dcf = gdfs_wk->dcf;` ne servent qu'à
   placer le pool. Ce sont des formes ordinaires (règles communes) ; elles sont versées parce qu'elles mettent
   l'objet à la bonne taille et améliorent trois voisines. À refuser si l'on juge `register` artificiel ici (retour
   à la forme de la phase 136 : 760).
2. **Structure DDS à 0x8C0080F0** (`SY_DDS_INFO`, P9.1760) : nom de travail du type ; aucun nom tiré d'un dump.
3. **Découpe de 8C5767BC** et types des champs de `gdfs_dds` (voir plus haut) : choix du lot 4.

## Fichiers modifiés

- `tests/mwshc/sdksrc/gdfs.c` : `gdfs_mount_disc` réécrite ; deux copies locales dans `gdFsLoadDirG` ; `gdfs_server_handler` et `gdFsExecServerG` en `@addr` ; `SY_DDS_APP_DIR` remplacé par la structure
  `SY_DDS_INFO` et `SY_DDS` ; commentaires `near` mis à jour (ligne « Phase 137 : … » sur chaque cible).
- `docs/45-codegen-patterns.md` : P9.1760 à P9.1765 (index et sections).
- `docs/241-sdksrc-3-lot2.md` : ce document (copie dans `pso/scratch/p137/lot2/`).

## Auto-contrôle

Tirage de 20 éléments sur 30 (graine 2026, `random.Random(2026).sample`) parmi : 9 lignes du tableau par fonction,
9 noms de travail, 2 conflits, 6 patterns, 4 faits de mount.

| # | Élément | Vérification | Résultat |
|---:|---|---|---|
| 1 | `gdFsInitG` | `lay.py` + `mw_compare.py` | 276/276, écart 24 : conforme |
| 2 | 8C576770 `gdfs_gdc_info` | relocation BSG+0, dump | conforme (« GDC Version 1.10… ») |
| 3 | 8C5767C8 `gdfs_da_sub1` | relocation BSG+0x58 (3), usages | conforme |
| 4 | `m19.f` 784 | `lay.py` | 784/700 : conforme |
| 5 | P9.1760 | désassemblage zone DDS | `mov.b @(12,r4)` : conforme |
| 6 | pool {FF0F, GetDirEnt} dans InitG | `mw_compare.py --diff` 8C375B38 | conforme (identique avec la forme retenue) |
| 7 | `gdFsOpenRangeG` | `mw_compare.py` | 7 octets, r2/r3 : conforme |
| 8 | conflit 8C5767BC | trois littéraux dans `gdFsDaReleaseG` | conforme |
| 9 | P9.1762 | `cl.py` (sans `register` 824, sans `p` 820) | conforme |
| 10 | 8C5767CC `gdfs_da_sub2` | relocation BSG+0x5C (2) | conforme |
| 11 | 8C5767AC `gdfs_subq_a` | relocation BSG+0x3C, `getsubq` | conforme |
| 12 | conflit 8C576792 | `globals.csv` | ligne `gdfs_app_dir_byte_d` s16 présente : conforme |
| 13 | P9.1765 | `lay.py` (une copie : 14 ; deux : 7) | conforme ; texte corrigé (le premier jet disait « non résolu ») |
| 14 | 8C5767B4 `gdfs_subq_c` | relocation BSG+0x44 | conforme |
| 15 | 8C5767B0 `gdfs_subq_b` | relocation BSG+0x40 | conforme |
| 16 | P9.1764 | variante `gs_img.f` | 672/453 : conforme |
| 17 | `gdFsGetStatG` | `mw_compare.py` | 179 (le tableau disait 180 : corrigé) |
| 18 | 8C40C8D0 `gdfs_wk` | relocation DSG+0 (15), dump 0x8C443520 | conforme |
| 19 | `gdfs_server_handler` | `run_proofs.sh gdfs.c` | passe : conforme |
| 20 | 8C576790 `gdfs_dds` | relocation BSG+0x20, `globals.csv` | conforme (absent, champs +2/+4 présents) |

Deux écarts trouvés et corrigés (17 et le texte de P9.1765).
