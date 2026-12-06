# 226 — Phase 122, lot 5 : routines assembleur de la libc SHC prouvées par la bibliothèque

_Lot outilleur de la phase 122. Worktree `wt/p122-5`, branche `phase122-5`, base `5910b983`.
2026-12-06. Brouillon : `scratch-5/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Cibles | 21 routines SHC écrites en assembleur (îlot `hitachi_libc`) |
| Prouvées (`@addr`, identiques à l'octet) | **21/21**, plus 5 sur décision de l'agent principal (§ 8) : 26 |
| Différentes | 0 |
| Relocations | 67 ; 52 vérifiées contre l'image, 15 masquées (longjmp ; 14 constantes de `__in_atans`) |
| `shc_matched` | 1 080/1 175 → 1 101 (21 cibles) → **1 105/1 175** ; octets 79,98 % → **83,22 %** (C408 comptera après la ligne de nom) |
| Contradictions (`check_proofs_symbols.py`) | 0 |
| Patterns versés dans docs/45 | aucun (pas de séquence de compilateur nouvelle) |

## 1. État des lieux des bibliothèques

Trois copies de `sh4nlfzn` dans `tools/external/katana-sdk-r10.1` (lecture seule) :

| Fichier | Format | Membres | Remarque |
|---|---|---:|---|
| `Hitachi/sh4nlfzn.lib` | bibliothèque SYSROF Hitachi (en-tête `LBR2`, dates `991004…`, soit le 4 octobre 1999) | non compté | non lue octet à octet : pas de lecteur SYSROF de bibliothèque dans le dépôt |
| `Gnu/libsh4nlfzn.a` | archive `ar` GNU, membres ELF32 SH little-endian (`*.obj.elf`), noms longs dans la table `//` | 371 | **choisie** : même nom que les étiquettes `r11.libsh4nlfzn.a.*` de l'image |
| `Mwerks/sh4nlfzn.elf.lib` | archive `ar`, membres ELF (`*.obj.o`) | 371 | les 371 membres ont **les mêmes octets** que ceux de `Gnu/` (seul le suffixe du nom change) |

Les deux copies ELF sont des conversions de la même bibliothèque. Leurs membres sont en
assembleur pour les helpers (`.text` seul, relocations RELA à addend nul et addend en place).

Balayage (outil de brouillon) : chaque fonction de chaque membre ELF, relocations masquées, est
cherchée dans `8C12B000-8C130000`. Toutes les fonctions de l'îlot `hitachi_libc` sont identiques
à un membre, sauf celles déjà prouvées par recompilation (non recherchées à part). La
bibliothèque du kit R10.1 suffit : aucune autre version n'est nécessaire.

**Correction de docs/07-compiler.md (§ 4 des limites, ligne ~373)** : « les routines de division
`8C12BE80…` ne correspondent pas par CRC aux `__divls`/`__divlu` de R10/R11 (tailles 178/166) ».
C'est faux pour R10.1 : `__divls` (180 octets avec le pool), `__divlu` (168), `__divws` (80),
`__modls` (200) et `__modlu` (184) sont identiques à l'octet, relocation vers `__errno` comprise.
La différence de CRC venait sans doute des 4 octets relogés ou du bourrage. À corriger par l'agent
principal (hors de mon chantier).

## 2. Routines prouvées

Fichier `tests/mwshc/shc/hitachi_libc_asm.c` (aucun code, seulement `@library` et `@addr`).

| Adresse | Nom de functions.csv | Membre | Symbole ELF | Octets | Relocations |
|---|---|---|---|---:|---|
| 8C12BAB8 | longjmp | longjmp.obj.elf | `_longjmp` | 116 | 1 masquée (`.bss` du membre, `8C4EA4E0`) |
| 8C12BB60 | r11.libsh4nlfzn.a._memcpy | memcpy.obj.elf | `_memcpy` | 190 | — |
| 8C12BC20 | r11.libsh4nlfzn.a._memmove | memmove.obj.elf | `_memmove` | 68 | — |
| 8C12BD54 | r11.libsh4nlfzn.a._setjmp | setjmp.obj.elf | `_setjmp` | 102 | — |
| 8C12BDBC | r11.libsh4nlfzn.a.__bfsbu | __bfsbu.obj.elf | `__bfsbu` | 56 | — |
| 8C12BDF4 | r11.libsh4nlfzn.a.__bfslu | __bfslu.obj.elf | `__bfslu` | 54 | — |
| 8C12BE2C | r11.libsh4nlfzn.a.__bfswu | __bfswu.obj.elf | `__bfswu` | 56 | — |
| 8C12BE64 | _bfxbu | __bfxbu.obj.elf | `__bfxbu` | 26 | — |
| 8C12BE80 | _divls | __divls.obj.elf | `__divls` | 180 | `__errno` = 8C4EA500 (@sym) |
| 8C12BF34 | _divlu | __divlu.obj.elf | `__divlu` | 168 | idem |
| 8C12BFDC | _divws | __divws.obj.elf | `__divws` | 80 | idem |
| 8C12C02C | _modls | __modls.obj.elf | `__modls` | 200 | idem |
| 8C12C0F4 | _modlu | __modlu.obj.elf | `__modlu` | 184 | idem |
| 8C12C1AC | _quick_evn_mvn | __q_fmvn.obj.elf | `__quick_evn_mvn` | 12 | — |
| 8C12C1B8 | _quick_odd_mvn | __q_fmvn.obj.elf | `__quick_odd_mvn` | 152 | 18 internes (table de saut), vérifiées |
| 8C12C250 | _quick_mvn | __q_mvn.obj.elf | `__quick_mvn` | 192 | 18 internes, vérifiées |
| 8C12C310 | _quick_strcpy | __q_scpy.obj.elf | `__quick_strcpy` | 4 | — |
| 8C12C314 | r11.libsh4nlfzn.a._quick_strcpy1 | __q_scpy.obj.elf | `_quick_strcpy1` | 100 | — |
| 8C12C378 | r11.libsh4nlfzn.a.__slow_mvn | __s_mvn.obj.elf | `__slow_mvn` | 56 | — |
| 8C12C3B0 | _slow_strcpy | __s_scpy.obj.elf | `__slow_strcpy` | 80 | `_quick_strcpy1` = 8C12C314 (@addr) |
| 8C12C400 | _slow_strcmp1 | __strcmp.obj.elf | `__slow_strcmp1` | 8 | — |

L'ordre des membres dans l'image suit l'ordre alphabétique de la bibliothèque (`__bfs*`,
`__bfx*`, `__div*`, `__mod*`, `__q_*`, `__s_*`, `__strcmp`). Le membre `__q_scmp`
(`__quick_strcmp`, 4 octets) n'est pas lié ; ses occurrences apparentes (C310, C37A, C3B0) sont
des suites de 4 octets communes à d'autres membres.

## 3. Noms : accord avec functions.csv

Aucune contradiction. Les noms de functions.csv sont les noms C (un « _ » de moins que le
symbole ELF) ou les étiquettes `r11.libsh4nlfzn.a.<symbole ELF>` ; `check_proofs_symbols.py`
les classe `identique` (14) ou `meme-role` (7, les étiquettes `r11.*`).

Écarts de **bornes** (pas de noms), à trancher :

- **`8C12C400 _slow_strcmp1`** (functions.csv : 162 octets) recouvre deux fonctions du membre
  `__strcmp` : `__slow_strcmp1` (8 octets, C400-C407) et **`__quick_strcmp1`** (160 octets,
  C408-C4A7). Le membre entier est identique à l'image. Ligne proposée pour faire de C408 un début
  (avec une `@addr 8C12C408 __quick_strcmp1` dans `hitachi_libc_asm.c`) ; un début SHC prouvé a
  besoin d'une ligne de nom (phase 112) :
  `8C12C408,_quick_strcmp1,…` dans `symbols/sdk-analysis-names.csv` (format à reprendre d'une
  ligne de la phase 112 ; provenance : membre `__strcmp.obj.elf` de `Gnu/libsh4nlfzn.a`, identique
  à l'octet). Je ne l'ai pas fait : `proof_starts` aurait ajouté un début sans nom (contradiction
  `nom-generique`), et symbols/ est hors de mon chantier.
- **`8C12C1B8 _quick_odd_mvn`** : 12 octets dans functions.csv, 152 dans le membre (le corps
  continue jusqu'à C250 ; table de saut de 18 adresses dans le pool). Même chose pour
  **`8C12C250 _quick_mvn`** : 116 contre 192. Les tables sont internes (adresses C1AC+k et C250+k) ;
  à voir avec `tools/jump_tables.py` si les corps Ghidra sont tronqués.

## 4. Changements d'outil

- `tools/mw_compare.py` :
  - `// @library katana:PATH membre` : bibliothèque du kit Katana, `PATH` relatif à
    `$KATANA_SDK_DIR` (défaut `tools/external/katana-sdk-r10.1`). Sans préfixe, rien ne change
    (runtime Metrowerks, `$MW_RUNTIME_DIR`). Fonction `library_path`.
  - `ar_members` lit les noms longs GNU (`/123` → table `//`). Sans effet sur
    `MSLRuntimeDC.LIB` (pas de table `//`).
  - `parse_object(obj, local_relocs=False)` : pour les bibliothèques Katana seulement, une
    relocation vers un symbole de section ou une étiquette locale de la même section devient
    `@rel:<décalage>` (vérifiée contre l'adresse de la fonction), avec addend = addend RELA + mot
    en place (GNU as pour SH garde l'addend en place). Les preuves mwshc et le runtime Metrowerks
    gardent l'ancien comportement (paramètre à `False`).
  - Relocation `_x` d'un membre ELF : cherchée aussi comme `x` dans les `@sym` (nom C de SHC, un
    « _ » de moins), donc `// @sym 8C4EA500 errno` vérifie `__errno`.
- `tools/run_proofs.sh` : variable `KATANA_SDK_DIR` ; un fichier `@library katana:` dont la
  bibliothèque manque est **sauté** (`SKIPPED`, compté dans « skipped »), comme un SHC absent.
  Le compte « runtime library » inclut ces fonctions.
- `tools/match_units.py` : `not_counted(text)` remplace le filtre `@(expect-fail|library)`. Un
  fichier dont toutes les lignes `@library` sont `katana:` est compté (fonctions des îlots SHC,
  donc `shc_matched`, jamais `matched` : hors des fonctions du jeu). Repris par
  `tools/check_proofs_symbols.py` (`load_proofs`) et `tools/translation_units.py`
  (`proved_units`). `tools/coverage.py` : docstring seulement.
- Le comptage ne dépend que du texte des fichiers : la reconstruction reste identique avec ou sans
  `tools/external` (fichier sauté, pas en échec, donc compté comme les autres preuves SHC).
- Non modifiés : `tools/missing_proofs.py`, `tools/phase_rows.py`, `tools/unit_census.py`
  excluent encore tout `@library` (lignes de `proofs.csv` écrites à la main, comme pour
  `runtime_lib.c`, voir § 6).

## 5. Vérifications

- `python3 tools/mw_compare.py tests/mwshc/shc/hitachi_libc_asm.c` : 21/21 MATCH.
- `tools/run_proofs.sh` complet : 0 échec (§ 7).
- `KATANA_SDK_DIR=/nonexistent tools/run_proofs.sh tests/mwshc/shc/hitachi_libc_asm.c` : SKIPPED,
  code 0.
- `tools/run_proofs.sh tests/mwshc/runtime_lib.c` : 44/44 (cas Metrowerks intact).
- `python3 tools/check_proofs_symbols.py` : 0 contradiction (14 967 fonctions prouvées).
- `python3 tools/coverage.py --no-append` : `shc_matched` 1 101/1 175, 81,40 % (avant : 1 080,
  79,98 %, mesuré en retirant le fichier).

## 6. Points à trancher

1. **Lignes de `symbols/proofs.csv`** (à ajouter par l'agent principal), sur le modèle de
   `runtime_lib.c` : `ADRESSE,symbols/functions.csv,NOM,fonction de libsh4nlfzn (Katana SDK R10.1 Gnu/libsh4nlfzn.a) identique a l'octet,tests/mwshc/shc/hitachi_libc_asm.c`
   pour les 21 adresses du § 2 (NOM = nom de functions.csv).
2. **Quatre autres fonctions non prouvées de l'îlot sont identiques à la bibliothèque** (code C
   compilé par SHC, pas de l'assembleur, donc hors de ma cible) : `8C12E4A0 _in_atans`
   (`_i_atans.obj.elf`, `__in_atans`), `8C12F7C0 _rnd` (`_rnd.obj.elf`), `8C12F950 _setsbit`
   (`_setsbit.obj.elf`), `8C12FF50 _xtostr` (`_xtostr.obj.elf`). Avec `fabsf` (`_fabsf.obj.elf`,
   autre lot), ce sont les 5 seules fonctions non prouvées de `hitachi_libc`. Une `@addr` de
   bibliothèque les prouverait (+4) ; à décider : la règle du projet préfère la recompilation
   pour du C.
3. Début `8C12C408 __quick_strcmp1` (§ 3) et correction de docs/07 (§ 1).
4. `Hitachi/sh4nlfzn.lib` (SYSROF) non comparée : inutile, les copies ELF suffisent.

## 7. Auto-contrôle

- 20 fonctions tirées au hasard (graine 2026) parmi les 21 : extraction indépendante de
  `mw_compare.py` (`ar x`, `sh-elf-objcopy -j .text`, `sh-elf-nm`, `sh-elf-objdump -r`), section
  entière comparée à l'image hors mots relogés : **20/20 identiques**.
- Suite complète `tools/run_proofs.sh` : 1 381 fichiers, 0 échec, 0 erreur ; recompilées 15 025, « runtime library » 65 (44 Metrowerks + 21 Katana) ; relocations 72 519 sur 74 196 vérifiées.

## 8. Suite : décisions de l'agent principal

- Ajoutées au même fichier, prouvées par la bibliothèque : **8C12C408 `__quick_strcmp1`** (assembleur,
  membre `__strcmp.obj.elf`, 160 octets) et quatre fonctions **C** compilées par SHC, identiques à
  l'octet mais prouvées par la bibliothèque, pas par recompilation (leurs sources restent `near`) :
  8C12E4A0 `__in_atans` (`_i_atans.obj.elf`, 484 octets), 8C12F7C0 `__rnd` (236), 8C12F950
  `__setsbit` (132), 8C12FF50 `__xtostr` (1 896). Un commentaire d'en-tête le dit.
- Nouveaux `@sym` (adresses de functions.csv) : `strlen`, `_app_atans`, `_in_fmods`, `_in_ldexps`,
  `_its`, `_xti`. Les appels de `__in_atans` et `__xtostr` sont ainsi vérifiés. Restent masquées les 14
  relocations de `__in_atans` vers ses constantes (`__HLFPAIS`, `__IFNANS`…, autre section).
- Fichier : 26/26 MATCH ; `run_proofs.sh` sur le fichier : 0 échec, 52 relocations sur 67 vérifiées.
  `check_proofs_symbols.py` : 0 contradiction. `coverage.py --no-append` : `shc_matched` 1 105/1 175,
  83,22 %. 8C12C408 n'est pas encore une fonction de functions.csv : elle comptera après la ligne
  de nom et une passe.
- Ligne de nom à écrire dans `symbols/sdk-analysis-names.csv` :
  `8C12C408,_quick_strcmp1,island-analysis,certain,"nom de la preuve SHC a l octet tests/mwshc/shc/hitachi_libc_asm.c (membre __strcmp.obj.elf de libsh4nlfzn Katana SDK R10.1; phase 122 docs/226)"`
- Lignes de `symbols/proofs.csv` (26) : `scratch/p122/lot5-rows.csv` (hors dépôt), au format des
  lignes de `runtime_lib.c`.
