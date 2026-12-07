# 232 — Phase 128, lot 5 : `sdk_text` restant et hygiène des noms du kit (US3)

_Lot `sdk_text` de la phase 128. Worktree `wt/p128-5`, branche `phase128-5`, base `837a2c34`.
2026-12-07. Brouillon : `scratch-5/` (non versionné : recensements, contrôles, lignes de `proofs.csv`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| `sdk_matched` | 4 608/4 894 | **4 712/4 894** (+104) |
| `sdk_matched_bytes_pct` | 93,87 % | **96,41 %** |
| Prouvées par R10.1 | 4 207 | 4 294 (+87) |
| Prouvées par R11b | 401 | 418 (+17) |
| Courtes sans ancrage | 14 | **2** (`mwPlyGetBright`, `mwPlyGetBrightOfst`) |
| Lignes pour `proofs.csv` | — | **104** (`scratch-5/lot5-rows.csv`) ; 0 changée ; 0 disparue |
| `run_proofs.sh tests/mwshc/sdk/*` | 4 608 | 21 fichiers, **4 712/4 712**, 0 échec |
| `run_proofs.sh` (suite entière) | — | 1 405 fichiers, **0 échec** ; bibliothèque 4 787 |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| `check_bodies.py --check` (journal du dépôt principal + `-v` de `sdk/`) | OK | **OK** (0 début non prouvé dans une étendue) |
| `@addr` de `sdk/` disparues | — | 0 (104 ajoutées ; 2 `@sym` retirés : fonctions désormais étiquetées) |
| Point fixe R10.1 → R11b → R10.1 → R11b | — | atteint (md5 des 21 fichiers identique) |
| `match_sdk_libs.py` relancé | effaçait 7 lignes | **fichier inchangé** (`cmp` identique) |
| Renommages | — | `malloc9_base` → `sygMallocBase`, `malloc9_freep` → `sygMallocFreep` |

Gains par règle : code statique de tête 88 (R10.1 71, R11b 17), ordre du lien 11, préfixe 4,
ancrage par un autre candidat 1.

## 1. Lignes manuelles de `sdk-matches.csv` protégées

- `tools/match_sdk_libs.py` : `HAND_EXACT_ROWS` (les 7 adresses de la phase 127) et
  `HAND_EXACT_TAG` (« ajoute a la main », présent dans leurs notes). Même modèle que
  `HAND_ISLAND_ROWS`.
- `kept_rows()` relit le fichier de sortie. Les lignes de `HAND_EXACT_ROWS` sont gardées telles
  quelles ; une ligne générée à la même adresse est écartée. Une ligne qui porte le marqueur sans
  être listée arrête l'outil (message), sans rien effacer.
- Deuxième cause d'écart, trouvée en vérifiant : sans `--extra`, l'outil effaçait aussi les 368
  lignes R11b et SL2.00J (phase 14). Leurs bibliothèques Mwerks ne sont plus sur cette machine
  (seul `katana-sdk-r11b/Gnu/` existe ; `--extra` avec Gnu donne d'autres noms de membres et de
  bibliothèques, 375 lignes différentes). Sans `--extra`, ces lignes sont désormais gardées ;
  `--drop-extra` les retire.
- `EXTRA_EXCLUDE` garde ses six adresses `malloc9`/`free9` : un `--extra` futur n'écrira pas une
  seconde ligne (noms Mwerks) à côté de la ligne à la main. Commentaire ajouté.
- Contrôles (copie du CSV dans le brouillon) : `match_sdk_libs.py --out COPIE` puis `cmp` :
  identique, deux fois de suite, aussi avec `--stats`. Partie R10.1 seule : identique au fichier
  versionné hors des 2 lignes à la main R10.1 (`malloc`, `njFraction`). Garde : une ligne au
  marqueur déplacée à une adresse non listée arrête l'outil avec le message.

## 2. Globales `malloc9_base` et `malloc9_freep`

### Preuve

Membre R11b `Gnu/libshinobi.a` `syMalloc_.obj.elf`, symboles de la section `BSG` :
`_sygMallocIFPtr` +0x0, `_sygMallocBase` +0x4, `_sygMallocFreep` +0x24 (aucun autre symbole dans
`BSG`).

- La section `PSG` du membre est placée en 8C379B88 (`syMallocInit`, offset 0 ; `_syMalloc_default_malloc`
  à +0xE2 = 8C379C6A, prouvé en phase 127).
- 13 relocations `R_SH_DIR32` vers `BSG` (addendes en place : 0, 4, 0x24, 0x28, 0x2C, 0x30).
  Les mots de l'image aux mêmes offsets donnent tous la base 8C578208 : +0 → 8C578208,
  +4 → 8C57820C, +0x24 → 8C57822C, +0x28 → 8C578230, +0x2C → 8C578234, +0x30 → 8C578238.
- Donc 8C57820C = `_sygMallocBase`, 8C57822C = `_sygMallocFreep`. Le type `Malloc9Header` fait
  0x20 octets : il remplit exactement +0x4 à +0x24.
- 8C578230 à 8C578238 (`malloc9_heap_*`, `solo-enhancement`) : aucun symbole dans le membre
  (statiques). Noms gardés.

### Changement

`symbols/globals.csv` : deux lignes, nom et note (provenance `manual`, confiance `certain`
inchangées ; la note cite le membre, la base et l'ancien nom).

### Usages de l'ancien nom

| Lieu | Décision |
|---|---|
| `build/decomp/8C37xxxx.c`, `build/src/sdk/shinobi.c` | régénérés par les passes : suivent seuls |
| `docs/13-globals.md` (lignes 153-154, tableau des globales) | à aligner par l'agent principal (hors lot) |
| `docs/231-near-8.md`, `docs/231-near-8-lot5.md` | historiques : à laisser |
| `symbols/types/globals.h` (`Malloc9Header`) | type sans nom du kit : gardé |
| preuves (`tests/`) | aucun usage |
| notes de `globals.csv` qui citent `malloc9(...)` | visent l'enveloppe du jeu `malloc9` (8C011ECC) : justes |

## 3. Règles nouvelles de `sdk_library_proofs.py`

### 3.1 Code statique de tête (`@head`) : +88

Constat : beaucoup de membres ont des fonctions statiques **avant** le premier symbole de leur
section (symboles locaux retirés). Exemple : `njDrawLine2D_.obj.elf`, section `PSG` de 0x8E0
octets, premier symbole `_njDrawLine2D` à 0x85C. Ces octets n'appartiennent à aucun symbole :
ni les règles des phases 123 à 127 ni les tranches ne les voyaient. La phase 126 avait conclu « fonctions
propres à la version du jeu » en regardant seulement la voisine de gauche.

Règle : quand le premier symbole `sym` d'une section est prouvé par le même calcul en A, la tête
va de A − offset(sym) à A. Si toute la tête est égale à l'image (mots relogés masqués), chaque
début de `functions.csv` dans la tête reçoit une tranche `@head:sym[0xS:0xE]` (offsets depuis le
début de la section) jusqu'au début suivant ; la dernière finit à A. Mêmes contrôles que les
tranches de la phase 124 (taille de `functions.csv` ≤ tranche, sinon rejet `tete-borne`) ; les
tranches d'une tête tombent avec l'étiquette de `sym`.

Outils hors lot touchés (petits ajouts, à relire) :
- `tools/mw_compare.py` : `parse_object(local_relocs=True)` (bibliothèques Katana seulement) ajoute
  la pseudo-fonction `@head:<premier symbole>` ; la recherche par sous-chaîne l'ignore (constante
  `HEAD`). Docstring complétée.
- `tools/check_proofs_symbols.py` : une tranche `@head:…` est `preuve-generique` (la preuve ne
  nomme pas la statique), comme une tranche à S > 0.

24 têtes R10.1 (71 débuts) et 1 tête R11b (`gdctl_.obj.elf`, 17 débuts) : `njDrawTriangle2D_` 12,
`njDrawLine2D_` 8, `njCameraMotion_` 8, `njDrawPolygon2D_` 7, `bgplane_kamui_lib_` 5,
`njMotSrc_` 4, `gdDec_` 4, et 17 têtes de 1 ou 2 débuts (libninja, libmodem, libcri_adxs,
libsofdec, libtcp, libshinobi).

### 3.2 Ordre du lien : +11

`MPVMDEC_*` (5) et `MPVMMC_*` (6), `rts` de 4 octets : aucun symbole de 8 octets ou plus dans leur
membre, donc pas d'ancrage (phase 127). Règle : quand les membres voisins dans l'archive ont leur
section placée par ce calcul, et que **tous** les membres entre eux pavent l'écart exactement
(alignement de chaque section), chaque fonction égale à l'image à sa place, à un début de même nom,
elle est prouvée. Ici : `mpv_mc` (section de 0x18 octets en 8C369118) finit en 8C369130 ;
`mpv_mdec` (0x14) et `mpv_mmc` (0x18) remplissent 8C369130 à 8C36915C ; `mpv_vlc` commence en
8C36915C. Ordre de l'archive identique dans R10.1 et R11b (`mpv_lib`, `mpv_mc`, `mpv_mdec`,
`mpv_mmc`, `mpv_vlc`).

### 3.3 Préfixe : +4

Membre du même nom dont le code égale l'image sur tout le corps de `functions.csv`, avec tous les
littéraux et cibles de saut qu'il atteint (relatifs au PC), mais qui diffère après (autre version
du membre). Tranche `sym[0x0:0xE]`, E = premier octet différent (ou début suivant), E ≥ taille.
Prouvées : `gdFsGetLE4` (E = 0x26), `syRtcCountToDate` (0x14E), `sum_cul` (0x24),
`TCP_CancelAllTimer` (0x28). Refusées : `TIMER_GetCounter` (littéral à +64, au-delà),
`gdFsReinitG` et `gdFsLoadDirG` (R11b ; sauts et littéraux au-delà).

### 3.4 Ancrage par un autre candidat : +1

`kmSetForwardClipping` (8C3C470E) : deux membres de même nom et mêmes octets. Le générateur ne
gardait que le premier (`libkamui2.a kmDeletedFunc_km2misc_lib_`), sans voisin. Le second,
`libninja.a kmglobal_kamui_lib_` (+0x5EE, juste avant `_kmResetRenderer` +0x5F2 prouvé en
8C3C4712), l'ancre. Tous les candidats sans désaccord de relocation sont maintenant essayés.

### Lignes de `proofs.csv`

Format des lignes de bibliothèque existantes ; la note dit la règle (« tranche … du code statique
avant SYM (premier symbole de sa section ; fonction statique sans symbole) », « ordre du lien :
section du membre entre P et Q », « prefixe : … la suite du membre differe (autre version) »).

## 4. Classement des 182 restantes

| Bloc | Fonctions | Version de l'image / du kit | Cause |
|---|---:|---|---|
| mwSfd (`mwsfd`, `mwsfdsub`, `mwsfdifx`, libsofdec) | 58 | « 2.28PSO2B » du 16 avril 2001 ; kits : 2.28 de 2000 | build propre à PSO ; aucun kit. Dont `mwPlyGetBright(Ofst)` (6 o., ancrage contraire), `mwSfdExecDecSvrHndl` et `mwPlySetCompoMode` (relocation interne) |
| Pilote Ethernet `dl` (`dl_*`, `ETD_*`, libNexGen) | 41 | `dl` 0.35 du 23 oct. 2000 ; absent de R10.1 ; R11b `ngos_ETD_*` autre version | autre version ; 27 statiques sans nom du kit |
| ntTcp (`OS_*`, `pd_ftp_*`, `TCP_*`, `AT_*`, libtcp) | 29 | ntTcp 1.05 du 17 oct. 2000 ; R10.1 1.05 du 19 janv. 2000 ; R11b sans libtcp | autre build |
| fmMng (`fm_*`, libshinobi) | 13 | 1.04, même build que R10.1 | **faux début** 8C3856F0 (ci-dessous) |
| gdFs (libshinobi) | 12 | 1.12 ; R10.1 1.09, R11b 1.11 | Shinobi 1.757 |
| syRtc | 12 | 1.03 ; kits 1.02 | Shinobi 1.757 |
| syExtChk | 7 | 2.03 ; R11b 2.02 | Shinobi 1.757 |
| syG2 | 4 | 1.02.02 ; R11b 1.02.00 | Shinobi 1.757 |
| syDds | 2 | 1.11 ; kits 1.00 | autre version |
| `njTexMemCopy` | 1 | même version | borne (`functions.csv` 26 contre membre 10) |
| `mainana_launch`, `FUN_8c3fff84` | 2 | — | code du lanceur, probablement du jeu : copie la charge MAINANA (8C407A58, 0x3AA4 octets) en 8CE08300, écrit « YAMA », saute ; drapeau en 8C0080FE |
| `mwMngPreInit_wrap` | 1 | — | 6 octets ; mêmes octets que `_njSetFogDensity`/`_kmFreeFixedTextureArea` (12 o.) : coïncidence |

Prouvables sans nouveau kit, après correction de bornes (hors lot) :

- **fmMng** : la tête de `fm_.obj.elf` (0x458 octets avant `_fmMngInit`) est égale à l'image. Le
  début 8C3856F0 (`fm_mem_equal`, 24 o.) est faux : c'est le test de boucle de 8C3856E0
  (`bra 8C3856F0` ; seul appel `bsr 8C3856E0` en 8C385BCC ; aucun littéral). Sa taille déborde
  sur 8C3856FC : rejet `tete-borne`. Retirer ce début et rendre 8C3856E0 entier (28 o.) ferait
  passer les 12 restantes.
- **Trois débuts absents** (code de tête sans début de `functions.csv`, prologue
  `fmov fr15,@-r15 ; sts.l pr,@-r15`) : 8C39A9B4 (0x98 octets, avant 8C39AA4C), 8C39B4FC (0x98,
  avant 8C39B594), 8C39D300 (0xBC, avant 8C39D3BC). Statiques en tête de `njDrawLine2D_`,
  `njDrawPolygon2D_`, `njDrawTriangle2D_`. Une fois ajoutés, le générateur les prouve (+3).
- **Nom CRC faux** : 8C356BD8 `r8.libsofdec.a._ADXB_CheckAiff` est la statique de tête de
  `adx_baif.obj.elf` ; le vrai `_ADXB_CheckAiff` est en 8C356EBA (`r11.libsofdec.a._ADXB_CheckAiff`,
  prouvé). Deux fonctions portent le même nom C. Proposition : nom d'analyse pour 8C356BD8.

## 5. Autre version du kit

- **Cherché** : une version avec Shinobi 1.757 (31 oct. 2000). R10.1 a 1.68, R11b 1.73 (recompilé
  le 28 fév. 2001), SL 2.00J Shinobi 2.20 (autre branche, phase 14).
- **Téléchargé** (archive.org, item `dc_sdks`) : « Dreamcast SDK (Sega Library) Ver.1.55J (Vol.3)
  (For CodeWarrior Users) (Japan)_redump.zip », 236 609 402 octets, sha256
  `f93e4fb33f3afc66fe32396d516385c3ed93fd85e034c8bc1b13a52ab57c7760` ; image
  `DCSDK_155J_3.bin` (MODE1/2352, 370 505 856 octets, sha256 `c861cd79…c027a4`). Répertoire neuf
  `tools/external/katana-sdk-sl1.55j/`. Extraction : `python3 -I -m zipfile`, puis lecteur ISO9660
  écrit au brouillon (`scratch-5/bin/iso.py`, `-I`) ; rien n'a été exécuté. Contenu :
  `CODEWA~1/…/SHINOBI/LIB/` (23 `.LIB`/`.ELF` Mwerks : `SHINOB~1.LIB`, `NINJAE~1.LIB`,
  `SOFDEC~1.LIB`, `CRI_AD~1.LIB`…), options ASK, DREPASS, SOUND.
- **Résultat** : kit de **juillet 1999** (Shinobi 1.61, gdFs 1.08, Ninja 01100100, mwSfd 1.30) :
  plus ancien que R10.1 pour chaque module. Aucun gain possible. **Supprimé** (585 Mo) ; aucune
  variable `KATANA_SDK_DIR_*` ajoutée. La numérotation japonaise ne suit pas les dates : 1.55J
  précède R10.1.
- Restes : aucune version Katana connue n'a Shinobi 1.757 ni ntTcp d'octobre 2000. Deux pistes
  hors du Katana SDK au sens strict, **non téléchargées** (accord de l'utilisateur requis) :
  `NETSDK104.zip` (essayé ensuite, ci-dessous) et `Naomi SDK 001002.zip` (282 Mo, 2 oct. 2000 ;
  Naomi, pas Dreamcast).
- **NETSDK104** (accord de l'utilisateur transmis par le coordinateur, après la première remise) :
  `https://archive.org/download/dc_sdks/NETSDK104.zip`, 3 417 193 octets, sha256
  `55da1ddee47bcbcd8c617914be6e6bf9e457059333d83c5e382f561a381f4ab4`. Contient une seule image
  `NETSDK104.ISO` (12 507 136 octets, sha256
  `8cb00583d23aa35a0d87b78c3e0e7f142cf32bbbfb9797d94fde2b982801e2f7`). Répertoire neuf
  `tools/external/netsdk104/` (`zip`, `disc/`, `iso/`). Extraction : `python3 -I -m zipfile`, puis
  `scratch-5/bin/iso.py` en `-I` ; rien n'a été exécuté (le disque porte des `.EXE` d'outils ASK,
  non ouverts). Contenu : 12 bibliothèques `NETWOR~1/SHINOBI/LIB/*.LIB` (ASK, ASKDIC, DMCAST, DNS,
  IRC, MAIL, MDMAPI, MODEM, NT_UTL, PPP, SOCKET, TCP), documents, exemples.
- **Résultat NETSDK104 : aucun gain, aucune étiquette.**
  - Format : bibliothèques Hitachi SYSROF (en-tête `E0 2E`), pas des archives ELF. `mw_compare.py`
    ne les lit pas comme membres.
  - Versions : toutes de 1999. `ntTcp` 1.00 du 21 sept. 1999 ; l'image a 1.05 du 17 oct. 2000, et
    R10.1 déjà 1.05 du 19 janv. 2000. `ntPpp` 1.00 (image 1.05), `ntDns` 1.00 (image 1.07),
    `mdmAPI` 3.00 d'oct. 1999, `MODEM` daté de 1998. Plus ancien que R10.1 pour chaque module.
  - Pilote Ethernet `dl` 0.35 : absent (seul `_DL_Init`, la couche liaison de PPP). Aucun `ETD_*`.
  - Donc aucune des 29 fonctions ntTcp ni des 41 du pilote `dl` ne peut être identique à l'octet.
    Pas d'étiquette `netsdk104:` ni de variable `NETSDK104_DIR` (rien à prouver avec). Les fichiers
    sont gardés dans `tools/external/netsdk104/` (15 Mo), non versionnés ; à supprimer si on veut.
- Une étiquette `katana:sl1.55j:…` aurait demandé d'élargir `KATANA_VERSION` de `mw_compare.py`
  (`r[0-9]…` aujourd'hui) à un préfixe `sl` ; inutile ici, non fait.

## Auto-contrôle (graine 2026)

20 étiquettes tirées au hasard parmi les 104, vérifiées sans `mw_compare.py` ni le générateur
(`scratch-5/bin/selfcheck.py`) : membre extrait par `sh-elf-ar`, symboles par `sh-elf-objdump -t`,
section par `sh-elf-objcopy -O binary`, mots relogés de `sh-elf-objdump -r` masqués ; pour une
tête, la base de section recalculée depuis l'étiquette du premier symbole. **20/20** : octets
identiques, ancrage d'accord (14 têtes dont 5 R11b, 5 ordre du lien, 1 préfixe).

## Points à trancher

1. **Intégrer les 104 lignes** de `scratch-5/lot5-rows.csv` dans `symbols/proofs.csv`.
2. **Outils hors lot** : `tools/mw_compare.py` (pseudo-fonction `@head:`) et
   `tools/check_proofs_symbols.py` (une ligne). Nécessaires aux 88 têtes. Le lot 6 touche peut-être
   `mw_compare.py` : fusion à faire à la main.
3. **Règle du préfixe** (4 fonctions) : la preuve porte sur le corps et ses littéraux, pas sur tout
   le membre (autre version). Accepter, ou retirer ces 4 (`prefix` dans le générateur).
4. **Bornes** : retirer le faux début 8C3856F0 (+12 fmMng) ; ajouter 8C39A9B4, 8C39B4FC, 8C39D300
   (+3). Puis relancer le générateur (R10.1 puis R11b).
5. **Nom** de 8C356BD8 (`r8.libsofdec.a._ADXB_CheckAiff`, statique de tête) ; `docs/13-globals.md`
   à aligner sur `sygMallocBase`/`sygMallocFreep`.
6. **NETSDK104** : essayé après accord (§ 5) : kit de 1999, format SYSROF, aucun gain. Garder ou
   supprimer `tools/external/netsdk104/`.

## Écarts aux consignes

- `tools/mw_compare.py` et `tools/check_proofs_symbols.py` ne sont pas dans la liste du lot :
  changements additifs, seulement pour les bibliothèques Katana et les étiquettes `@head:`.
- Scripts du brouillon (`census.py`, `heads.py`, `prefix.py`, `selfcheck.py`) lancés sans `-I` :
  ils importent les outils du worktree ; les archives du kit sont lues comme données. Le lecteur
  ISO et l'extraction du zip téléchargé ont tourné en `python3 -I`.
- `check_bodies.py` a lu le journal du dépôt principal (lecture seule) fusionné avec le journal
  `-v` de `sdk/`.

## Fichiers modifiés

- `tools/match_sdk_libs.py` : `HAND_EXACT_ROWS`, `HAND_EXACT_TAG`, `kept_rows()`, `--drop-extra`.
- `tools/sdk_library_proofs.py` : têtes, ordre du lien, préfixe, essai de tous les candidats courts,
  `exec_sections`/`SECS`, `pc_refs`, résumé et lignes `--rows`.
- `tools/mw_compare.py`, `tools/check_proofs_symbols.py` (voir point 2).
- `tests/mwshc/sdk/` : 7 fichiers régénérés (aucun neuf ni supprimé).
- `symbols/globals.csv` (2 lignes).
- Ce document.
