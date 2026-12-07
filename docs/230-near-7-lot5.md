# 230 — Phase 126, lot 5 : `sdk_text` par le Katana SDK R11b (US2)

_Lot `sdk_text` de la phase 126. Worktree `wt/p126-5`, branche `phase126-5`, base `c9327e12`.
2026-12-07. Brouillon : `scratch-5/` (non versionné : lecteur InstallShield, recensements)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| `sdk_matched` (`coverage.py --no-append`) | 3 799/4 894 | **4 141/4 894** |
| `sdk_matched_bytes_pct` | 88,18 % | **93,46 %** |
| Fonctions prouvées par R11b | — | **342** (33 946 octets), 8 fichiers |
| dont étiquettes en tranche | — | 45 (9 fonctions de membre : 9 entrées + 36 statiques) |
| Lignes pour `proofs.csv` | — | 342 (`scratch-5/lot5-rows.csv`), 0 changée, 0 disparue |
| `run_proofs.sh tests/mwshc/sdk/*.c` | 13 fichiers | 21 fichiers, 4 141/4 141, 0 échec |
| `run_proofs.sh` (suite entière) | — | 1 405 fichiers, **0 échec** ; bibliothèque 4 216 |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| `check_bodies --check` (journal du dépôt + journal `-v` de `sdk/`) | OK | **OK** (0 début coupé) |
| `matched`, `shc_matched` | — | inchangés (fichiers `sdk/` comptés à part) |

Par bibliothèque (R11b) : libcri_adxs 149, libsg_mw 91, libshinobi 48, libmodem 45, libninja 6,
libNexGen 1, libsg_sd 1, strt2.obj 1.

## 1. Source

**Kochise/dreamcast-docs** (source de R10.1) : seul R10.1 y est. Arbre lu par l'API GitHub
(`git/trees/master?recursive=1`, 48 530 entrées, tronqué) : `SDK/EXES/INSTALL KATANA SDK/INPUT/`
ne contient que `R10.1_000518`. Aucune autre version.

**archive.org, item `dc_sdks`** (<https://archive.org/details/dc_sdks>), déjà repéré en phase 11
(docs/50 § 6.2) : `Sega Katana Development Software - Release 11b.zip`, 557 658 058 octets.
« Built on Wed Feb 28 22:20:50 2001 ». InstallShield 6 : `data1.hdr` + 108 volumes `.cab`.

Téléchargement partiel : archive.org sert un membre du zip seul
(`https://archive.org/download/dc_sdks/Sega%20Katana%20Development%20Software%20-%20Release%2011b.zip/<membre>`).
Seuls trois membres ont été pris :

| Membre | Taille | sha256 |
|---|---:|---|
| `data1.hdr` (table des fichiers) | 491 084 | `dea6ef3cd9d8fd0f35fe768f9833699d80e177654fa4c1d53d4a458e36f742f9` |
| `data107.cab` | 2 621 440 | `c6dcf13c1cf6c85ce77aaebb019f4468c42799c730e00dfd6ea10a692c8d9ecb` |
| `data108.cab` | 2 621 440 | `e38f4e6408b39083544a32d483fc9406df91467339f3bd9f7f0a144b46c0ec96` |

Total 5,7 Mo (au lieu de 558 Mo). La table de `data1.hdr` place les 66 fichiers de `Gnu\` dans
les volumes 107 et 108. Ni installeur, ni documents, ni exemples.

Lus aussi (pages, pas de binaire) : la liste du zip (`.../Release%2011b.zip/`, HTML) et les
métadonnées de l'item (`https://archive.org/metadata/dc_sdks`).

**Extraction** : lecteur InstallShield 6 écrit pour ce lot (`scratch-5/is6.py`, Python seul,
`python3 -I`, disposition d'après unshield, de mémoire ; rien de téléchargé pour lire). Fichiers
compressés par blocs (longueur 16 bits + deflate brut). Les 66 fichiers ont la taille et le MD5 de
la table. Rien n'a été exécuté.

**Rangement** : `tools/external/katana-sdk-r11b/` (répertoire neuf) : `cab/` (les trois membres)
et `Gnu/` (66 fichiers : 51 archives `.a`, 15 objets). Hors dépôt.

**Versions** (chaînes des bibliothèques) : R11b a les mêmes builds que le jeu pour Ninja
(01100114, 3 juillet 2000), modem (1.0311, 3 oct. 2000), sd (2.02.08), ADXT/SFA (5.88) et mwPly
(2.05, 30 mai 2000). Pas pour Shinobi : le jeu a 1.757 (31 oct. 2000, gdFs 1.12, syRtc 1.03),
R11b a 1.73 (recompilé le 28 fév. 2001, gdFs 1.11, syRtc 1.02). Ni pour mwSfd : le jeu a
« 2.28PSO2B » (16 avril 2001, build propre à PSO), R11b « 2.28 » du 25 fév. 2000.

## 2. Méthode

### Outils

- `tools/mw_compare.py` : `// @library katana:VERSION:PATH membre`. `VERSION` suit `r[0-9][0-9a-z.]*`.
  Répertoire `$KATANA_SDK_DIR_<VERSION>` (majuscules, `.` → `_` : `KATANA_SDK_DIR_R11B`), défaut
  `tools/external/katana-sdk-<version>`. Sans version : `$KATANA_SDK_DIR` (R10.1), inchangé.
  Fonctions ajoutées : `katana_split`, `katana_dir_var`, `katana_dir`.
- `tools/run_proofs.sh` : même règle pour le saut. Sans la bibliothèque : `SKIPPED`, code 0
  (essayé avec `KATANA_SDK_DIR_R11B=/nonexistent`).
- `tools/sdk_library_proofs.py --sdk-version r11b` : mêmes règles qu'en phases 123 et 124 (même
  nom, 8 octets au moins, relocations d'accord, tranches). Fichiers `katana_r11b_<lib>.c`. Une
  fonction déjà prouvée par un autre fichier, R10.1 de `sdk/` compris, n'est pas reprise. R10.1
  (sans option) reste premier. `--write` ne supprime que les fichiers de sa version (lue dans la
  ligne `@library`). Lignes `--rows` : « Katana SDK R11b Gnu/LIB membre M ».

### Étiquette

`// @library katana:r11b:Gnu/libsg_mw.a membre`. Pourquoi cette forme : elle garde le préfixe
`katana:`, que `match_units.not_counted()`, `coverage.py` et `mw_compare.py` testent déjà. Une
seule variable d'environnement aurait forcé un seul kit à la fois pour toute la suite.

Contrôle : `match_units.not_counted()` rend `False` pour ces fichiers ; `coverage.py` les compte
dans `sdk_matched` (3 799 + 342 = 4 141).

### Effet sur deux fichiers R10.1

Après l'écriture des fichiers R11b, la régénération R10.1 change deux listes `@sym`
(`katana_libninja.c` : +2, `_njCnkEasyShapeLinearPoint` et `_njCnkEasyMultiShapeLinearPoint` ;
`katana_libshinobi.c` : −1, `__vmsfs_dbg_out`). Cause : cinq fonctions que R10.1 choisissait puis
rejetait (relocation) sont maintenant prouvées par R11b, donc écartées avant. Elles ne prêtaient
plus leurs noms (symboles étiquetés exclus) ni leurs relocations. Aucune `@addr` ne change.
Point fixe : R10.1 → R11b → R10.1 → R11b ne change plus rien.

### Contrôles

- `run_proofs.sh tests/mwshc/sdk/*.c` : 21 fichiers, 4 141/4 141.
- Suite entière (`run_proofs.sh`) : 1 405 fichiers conformes, **0 échec**, 0 erreur ; recompilées
  15 041, bibliothèque 4 216 (4 141 + 75). Aucune `@addr` existante ne tombe.
- Auto-contrôle sans `mw_compare.py` : `_sdMultiUnitDownload` (`sd_multi_unit_download_.obj.elf`,
  section `PSG`, 296 octets) extraite par `sh-elf-objcopy`, 6 relocations de `sh-elf-objdump -r`
  masquées : 0 octet différent de l'image à 8C355D3C.

## 3. Ce qui reste (753 fonctions de `sdk_text` sans preuve)

Recensement `scratch-5/census.py` et `why.py` contre R10.1 et R11b :

| Catégorie | Fonctions | Lecture |
|---|---:|---|
| Nom du kit, membre de moins de 8 octets | 474 | **436 identiques à l'octet dans R10.1 et R11b**, 25 dans R11b seul, 13 dans R10.1 seul ; rejet `trop-court` (règle `MIN_SIZE = 8` de la phase 123) |
| Nom du kit, octets différents (autre version) | 123 | libsofdec 52 (mwSfd « PSO2B »), libshinobi 29 (Shinobi 1.757), libtcp 26, libNexGen 11, libsg_syDds 2, autres 3 |
| Nom du kit, tout le corps de `functions.csv` identique, membre différent après | 9 | ci-dessous |
| Sans nom du kit (statiques) | 147 | 11 avec des octets trouvés dans un membre |

Les 9 « corps identiques, membre différent après » : `gdFsGetLE4` (38/72), `gdFsReinitG` (R11b,
écart à +228 sur 248), `gdFsLoadDirG` (R11b, +238 sur 260), `syRtcCountToDate` (+334 sur 354),
`sum_cul`, `TIMER_GetCounter`, `TCP_CancelAllTimer` (R10.1 libtcp). La fin du membre (pool, code
suivant) diffère : autre version. `mwSfdExecDecSvrHndl` et `mwPlySetCompoMode` : identiques
masqués, mais une relocation interne vise un autre décalage (mwSfd propre à PSO). Non prouvés.

### Statiques sans nom (point 3)

- 36 statiques sont prouvées par des tranches R11b (dans les 342).
- 147 restent sans nom du kit. 96 ont deux voisines prouvées du même fichier (libninja 60,
  libshinobi 26, libsofdec 3, libtcp 3, libmodem 3, libcri_adxs 1). Pour aucune, le membre de la
  voisine ne couvre le début : la voisine est une fonction de membre entière, finie avant. La
  statique est donc une fonction propre à la version du jeu, absente de R10.1 et de R11b.
- Octets trouvés dans un membre (11) :
  - `malloc9` ×3 et `free9` ×3 (8C379C56…8C379D38) : identiques à l'entrée des fonctions
    R11b `_syMalloc`, `_malloc`, `_syMalloc_default_malloc`, `_syFree`, `_free`,
    `_syMalloc_default_free` (`syMalloc_.obj.elf`). Rejet `nom-different` : voir points à trancher.
  - `modff_wrap` 8C391198 : `_njFraction` (20 o. ; `functions.csv` 8).
  - `gdfs_dirrec_set_current` (dans `_gdFsReadWG` +0x66), `njsetlightcolor_scale_color` et
    `njsetlightintens_scale_color` (dans `_njLightOverhauserMotionF` +0x360) : code en ligne dans
    le membre, l'entrée du membre ne tombe sur aucun début. Pas de preuve.
  - `video_set_display_regs` 8C3891E0 (340 o.) : identique à `_kmiInitializeDisplayModule` +0xBA de
    R10.1 libkamui2. L'entrée tomberait en 8C389126, qui n'est pas un début. Le jeu a ce code en
    fonction séparée (Kamui du jeu : 1.11.0.0 de 1999). Pas un faux début établi.
- **Aucun début faux trouvé.**

### Autres versions

Aucune autre source sûre n'a été prise. Restes possibles : mwSfd « 2.28PSO2B » est propre au jeu
(aucun kit) ; Shinobi 1.757 n'est ni dans R10.1 (1.68) ni dans R11b (1.73). Les SEGA Library
japonaises (`dc_sdks` : 1.55J vol. 3 « For CodeWarrior Users », 236 Mo ; 2.00J, 514 Mo, Shinobi
2.20) sont des images disque entières (InstallShield 3 pour 2.00J) : pas de téléchargement partiel
possible, et la numérotation diffère. Non téléchargées.

## Points à trancher

1. **Intégrer les 342 lignes** de `scratch-5/lot5-rows.csv` dans `symbols/proofs.csv` (même format
   que les lignes `sdk/` ; la version R11b est dans l'hypothèse). Aucune ligne existante ne change.
2. **`MIN_SIZE = 8`** : 474 fonctions de moins de 8 octets ont un membre du même nom identique à
   l'octet (436 dans les deux versions). Les admettre (même nom, début exact) donnerait jusqu'à
   +474 dans `sdk_matched`. Règle de la phase 123, non changée ici.
3. **Noms `malloc9`/`free9`** (6 débuts) : R11b les nomme `_syMalloc`, `_malloc`,
   `_syMalloc_default_malloc`, `_syFree`, `_free`, `_syMalloc_default_free`. Renommés, cinq
   seraient prouvés par R11b ; `_syMalloc_default_malloc` (membre 186 o., `functions.csv` 148) est
   en plus une borne à relire.
4. **Autres `nom-different`** (R11b, déjà vus en R10.1 pour la plupart) : `mwPlySfdFinish` →
   `_SFMPS_Finish` (14 o.), `gdci_clear_handle` → `_MPSLIB_InitErrInf` (10 o.),
   `mwMngPreInit_wrap` → `_kmFreeFixedTextureArea` (12 o.), `modff_wrap` → `_njFraction` (20 o.),
   `OS_RcvTskWakeup` 8C3D58E0 → `_mdmCountryCodeClose` (libNexGen, 32 o.), `PKTDRV_GetIfnum`
   8C3D5BEC → `__eeprom_save_complete__Fv` (8 o.). Séquences courtes : à relire avant tout
   renommage.
5. **`match_sdk_libs.py --islands`** lit encore `katana-sdk-r11b/x/Libraries/Mwerks` (disposition
   de la phase 11). Ce lot n'a pris que `Gnu/` : `--islands` s'arrête toujours (répertoire absent),
   comme avant.
6. **`tools/external/katana-sdk-r11b/cab/`** (5,7 Mo) : garder pour réextraire, ou supprimer.

## Écarts aux consignes

- `census.py` et `why.py` (brouillon) ont tourné sans `-I` : ils importent les outils du worktree
  (`sdk_library_proofs`, `match_units`). Lancés depuis le brouillon, qui ne contient que mes
  scripts. Le lecteur des cabinets (`is6.py`) a tourné en `python3 -I`.
- Les outils du dépôt (`mw_compare.py`, `sdk_library_proofs.py`) lisent les archives R11b, comme
  ils lisent R10.1 ; lancés depuis le worktree.
- Deux fichiers R10.1 générés changent (`@sym` seulement, § 2), hors de la mission stricte.

## Fichiers modifiés

- `tools/mw_compare.py` : `katana:VERSION:PATH` (`katana_split`, `katana_dir_var`, `katana_dir`).
- `tools/run_proofs.sh` : saut selon la version.
- `tools/sdk_library_proofs.py` : `--sdk-version`, fichiers et lignes par version.
- `tests/mwshc/sdk/` : 8 fichiers neufs `katana_r11b_*.c` ; `katana_libninja.c`,
  `katana_libshinobi.c` régénérés (`@sym`).
- Ce document. Aucun fichier de `symbols/` touché.
