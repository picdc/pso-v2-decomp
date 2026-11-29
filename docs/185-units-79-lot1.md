# Phase 82, lot 1 : Hitachi SHC, outillage et calibrage

Spec : `specs/081-shc-1/` (US1, US2, SC-002). Worktree `phase82-1`.

## 0. Résumé

- **Outillage** : `tools/shc.sh` (SHC sous `wibo`, version au choix), annotation
  `// @compiler shc-5.1r13` reconnue par `tools/mw_compare.py` et `tools/run_proofs.sh`, comparaison
  par le listing `-show=object` (l'objet SYSROF ne se convertit pas en ELF), relocations vérifiées
  par `@sym` comme pour mwshc. Fichiers SHC dans `tests/mwshc/shc/`.
- **Calibrage** : SHC **5.1r03 à 5.1r13**, `-cpu=sh4 -endian=little -fpu=single`, `-optimize=1`
  (défaut). Version retenue : 5.1r13.
- **Preuves** : **32 fonctions d'îlots** à l'octet (17 de `hitachi_libc`, 15 du module vsync de
  `shc_misc_8C23C698`), 44 relocations sur 44 vérifiées contre l'image ; 2 contre-épreuves.
- **Suite** : 1 236 fichiers, 0 échec ; la partie mwshc est identique (1 231 fichiers, 13 199
  fonctions avant et après). `check_proofs_symbols.py -v` : 0 contradiction.
- **docs/45** : section P9 (P9.1 à P9.8) et 8 lignes d'index.

## 1. Outillage (US1)

### 1.1 `tools/shc.sh` (nouveau)

```sh
tools/shc.sh [-V VERSION] [options de shc] fichier.c       # VERSION : 5.1r13 par défaut
SHC_VERSION=5.0r31 tools/shc.sh -cpu=sh4 -endian=little -listfile=f.lis -show=object f.c
```

- Lance `$SHC_ROOT/shc-vVERSION/bin/shc.exe` (ou `SHC.EXE` : 5.1r01 et 5.1r08) sous
  `tools/external/wibo/wibo`, avec `SHC_LIB` = ce répertoire, `SHC_INC` = son `include/` s'il existe
  (5.1r13 seulement) et `SHC_TMP=.`.
- `SHC_TMP=.` : les versions 5.0 refusent un chemin long (« 3321 (F) Illegal environment
  variable ») ; le compilateur tourne donc dans le répertoire courant (temporaire de
  `mw_compare.py`).

### 1.2 `tools/mw_compare.py` (modifié)

- `compiler_of` accepte `shc-VERSION` (`shc-5.1r13`, `shc-v5.0r31`…) en plus de `r3`, `r3ide`,
  `mars`. Pour ces fichiers, `compile_source` appelle `compile_shc` :
  `tools/shc.sh -V VERSION -cpu=sh4 -endian=little <@flags> -listfile=out.lis -show=object
  -objectfile=out.obj in.c`.
- Les lignes entières `// …` deviennent `/* … */` dans la copie compilée (SHC 5.0 ne connaît pas
  `//`). Un `//` après du code reste une erreur pour 5.0.
- `parse_shc_listing` lit le listing : un mot par instruction, `.DATA.W/.L/.B` en petit-boutiste,
  `.SDATA` tel quel, `.RES.B/W/L n` en zéros, `<00000000>` = relocation `R_SH_DIR32` sur l'opérande
  du `.DATA.L` (`_sym`, `L123`, `_sym+4`, `H'00003FFC+_sym`). Une fonction va de son étiquette
  (`; function: NOM`, clé = nom C) à l'étiquette suivante de sa section, pool compris. La colonne
  SCT est tronquée à 3 caractères (`Pvs` pour `Pvs1` et `Pvs2`) : chaque début de section a sa clé.
- Relocations : un symbole `_f` se résout par une étiquette `@addr` de nom C `f` (seulement pour
  SHC : rien ne change pour mwshc), sinon par `@sym` ; une étiquette locale de la même section se
  résout par l'adresse de la fonction (`@rel:` interne) ; les autres (chaînes en section `C`,
  étiquettes d'autres sections) restent masquées.
- Sortie identique à mwshc (`MATCH`, `DIFF`, `n/m relocs checked`, `--diff`).

### 1.3 `tools/run_proofs.sh` (modifié)

- Liste aussi `tests/mwshc/shc/*.c`.
- Un fichier `// @compiler shc-VERSION` est sauté (`SKIPPED (SHC VERSION missing)`) si
  `$SHC_ROOT/shc-vVERSION/bin/shc.exe` (ou `SHC.EXE`) manque ; `SHC_ROOT` (défaut
  `tools/external/shc`) est exporté en chemin absolu. Le message de fin compte ces fichiers avec
  les autres sautés.
- Rien d'autre ne change : la suite mwshc garde ses 1 231 fichiers et ses 13 199 fonctions.

### 1.4 Pourquoi pas l'ELF

- `elfcnv.exe` (1.0D et 1.0G, les 11 versions) refuse un objet non lié : « Unknown relocation
  type, Section P, Relocation address 24 » sur le premier `.DATA.L _g`.
- `optlnksh.exe` est l'optimiseur inter-modules, sans sortie ELF ; `LNK.EXE` (6.0E) sort un module
  lié. Lier chaque fonction à son adresse demanderait de définir tous les externes : non tenté. Le
  listing donne les mêmes octets et les relocations par leur nom.

### 1.5 Fichiers de preuve (`tests/mwshc/shc/`)

| Fichier | Contenu | Résultat |
|---|---|---|
| `hitachi_libc.c` | 17 fonctions de la libc, une section par fonction | 17/17, 11/11 relocations |
| `vs_daemon.c` | 8C23C7A0..8C23C86A : `vs_ppp_daemon_task`, `vs_tcpip_daemon_task`, `vs_vsync_handler` | 3/3, 12/12 |
| `vs_sync.c` | 8C23C86C..8C23CA06 : `vsInitVSyncProc` … `vsGetTickCount` (12) | 12/12, 21/21 |
| `xfail_shc_and.c` | `vs_ppp_daemon_task` avec `&&` (P9.4) | échoue (attendu) |
| `xfail_shc_version.c` | `rand` seule, SHC 5.0r31 (P9.7) | échoue (attendu) |

Annotations : `@unit-partial hitachi_libc`, `@unit-partial shc_misc_8C23C698`, `@hypothesis`,
`@confirms`, `@sym`. Noms : ceux de `symbols/functions.csv` (la clé du listing est le nom C :
`strncat` pour `r11.libsh4nlfzn.a._strncat`, `_umemcmp`, `strtol_wrap`). `symbols/proofs.csv` n'est
pas touché.

## 2. Commandes exactes

```sh
tools/shc.sh -V 5.1r13 -cpu=sh4 -endian=little -fpu=single -listfile=out.lis -show=object -objectfile=out.obj in.c
python3 tools/mw_compare.py tests/mwshc/shc/vs_sync.c        # [--diff]
tools/run_proofs.sh tests/mwshc/shc/*.c
```

Balayage du brouillon (hors dépôt) : `sweep.py FICHIER "options" …` compile avec les 11 versions
et compare les `@addr` (même lecteur de listing).

## 3. Versions et options testées

Fichiers finaux recompilés par chaque version (même source, `@compiler` changé ; 5.0r10 sans
`-fpu`, qu'il refuse) :

| Version | `hitachi_libc.c` (17) | `vs_daemon.c` (3) | `vs_sync.c` (12) |
|---|---|---|---|
| 5.0r10 | 10 | 0 | 1 |
| 5.0r26, 5.0r28 | 15 (`sqrtf`, `rand`) | 2 (`vs_vsync_handler`) | 10 (`vsInitVSyncProc`, `vsFinishVSyncProc`) |
| 5.0r31, 5.0r32, 5.1r01 | 16 (`rand`) | 3 | 12 |
| 5.1r03, 5.1r04, 5.1r08, 5.1r11, 5.1r13 | **17** | **3** | **12** |

Options (5.1r13, fichiers finaux) :

| Option ajoutée | libc | vsync |
|---|---|---|
| aucune `-fpu` | 17/17 | 0/15 : `sts fpscr ; and 0xFFE7FFFF ; lds` autour de chaque appel |
| `-fpu=single` (retenue) | 17/17 | 15/15 |
| `-fpu=double` | ne compile pas (`_builtin_sqrtf` redéfini) | 15/15 |
| `-size`, `-loop` | 17/17 | 12/12 (`vs_sync.c`) |
| `-speed` | 14/17 | 12/12 |
| `-optimize=0` | 0/17 | 0/12 |

Non testés (aucun indice dans ces fonctions) : `-macsave`, `-round`, `-denormalize`, `-pic`,
`-string`, `-division`, `-align16`. `-endian=little` ne change pas le listing, seulement l'objet.

## 4. Preuves (SC-002)

32 fonctions, toutes dans des îlots SHC :

- `hitachi_libc` : `sqrtf` 8C12B388, `srand` 8C12B3C8, `strcat` 8C12B44C, `strcmp` 8C12B488, `strcpy`
  8C12B49C, `strlen` 8C12B4B0, `strncat` 8C12B4C0, `strncmp` 8C12B4F8, `strncpy` 8C12B538, `tolower`
  8C12B8F4, `toupper` 8C12B910, `memcmp` 8C12BB2C, `memset` 8C12BC64, `rand` 8C12BD28, `_umemcmp`
  8C12FB00, `abs` 8C1306B8, `strtol_wrap` 8C130768.
- `shc_misc_8C23C698` (module vsync) : `vs_ppp_daemon_task` 8C23C7A0, `vs_tcpip_daemon_task`
  8C23C7C4, `vs_vsync_handler` 8C23C7E0, `vsInitVSyncProc` 8C23C86C, `vsFinishVSyncProc` 8C23C8BC,
  `vsWaitVSync` 8C23C8CE, `vsStartPppDaemon` 8C23C90A, `vsStopPppDaemon` 8C23C912,
  `vsStartTcpipDaemon` 8C23C91A, `vsStopTcpipDaemon` 8C23C922, `vsEnterCriticalSection` 8C23C92A,
  `vsLeaveCriticalSection` 8C23C948, `vsPausePppDaemon` 8C23C95E, `vsPauseTcpipDaemon` 8C23C9D2,
  `vsGetTickCount` 8C23C9EE.

Faits de structure établis par ces preuves :

- La libc est un objet par fonction (pool propre, objets alignés sur 4 par l'éditeur de liens).
- Le module vsync est **deux objets** : 8C23C7A0..8C23C86A (pool commun 8C23C83C) et
  8C23C86C..8C23CA06 (pool au milieu de `vsPausePppDaemon` en 8C23C970, puis pool final 8C23C9F4).
- `vs_vsync_handler` donne la main au contexte TCP/IP puis au contexte PPP, `vsync_slot_count`
  fois (0x80 posé par `vsInitVSyncProc`) ; piles de 0x4000 octets remplies de 0xAA en 8C51FC54 et
  8C523C54, sommet passé à `cmInitContext` = base + 0x3FFC (relocations `H'00003FFC+_…` vérifiées).

## 5. Patterns versés dans docs/45

Section « P9 — Hitachi SHC » (avant la section 10) et 8 lignes d'index (après la ligne P1.18) :
P9.1 version, options, comparaison ; P9.2 `extu.b` après une copie de caractère ; P9.3
intrinsèques `_builtin_` (`strcpy`, `strcmp`, `get_imask`, `set_imask`, `sqrtf`) ; P9.4 deux `if`
imbriqués contre `&&` ; P9.5 globale `volatile` (`errno`), et ce qui n'en est pas ; P9.6 tâche sans
fin sans prologue ; P9.7 discriminants de version ; P9.8 dépendance au reste du fichier.

## 6. Impasses et essais

- **ELF** : voir §1.4. Le comparateur lit le listing.
- **Libc** : `strchr` (8C12B46C) non résolue. L'image garde la copie du pointeur en r6 et le
  caractère converti en r4 (`mov r4,r6 ; bra ; exts.b r5,r4`), et teste le zéro sans relire
  l'octet ; sept formes essayées (`while`/`for`, `char ch`, `c = (char)c`, paramètre `char`, lecture
  dans une locale), toutes à 17 à 32 octets d'écart.
- **Contexte du fichier** (P9.8) : `rand` correspond avec les 11 versions dans un essai à 9
  fonctions, avec 5.1r03+ seulement dans le fichier final et seule. Un essai à 7 fonctions (même
  début de fichier) échouait avec 5.0r10. Cause non trouvée (ordonnancement global ?).
- **`vs_ppp_daemon_task`** : `&&`, `while (1)`, `goto`, `== 1`, pointeur local : tous à 6 à 28
  octets d'écart ; seule la forme à deux `if` imbriqués correspond.
- **`vs_vsync_callback` volatile** : casse les 12 fonctions de `vs_sync.c` ; `vs_tick_count`
  volatile ne change rien dans `vs_sync.c` mais casse `vs_vsync_handler`.
- Non tentés : `_fmtin`/`_fmtout`, `sprintf`/`sscanf`/`vsprintf` (va_list de SHC à recréer : le
  dernier paramètre nommé est sur la pile), flottants `_in_*`, helpers `__xxx` (souvent de
  l'assembleur), `scif` (P1.11 : impasse mwshc, à reprendre avec SHC), `access_ppp_tcp`,
  `dricas_auth`.

## 7. Points à vérifier par l'agent principal

- **Couverture** : `match_units.py`, `coverage.py` et `check_proofs_symbols.py` lisent
  `tests/mwshc/**` : les 32 fonctions SHC comptent déjà comme prouvées (13 196 fonctions au contrôle,
  13 164 + 32). Décider si les îlots entrent dans le pourcentage recompilé de SC-001.
- **Autres outils de la passe** : `proof_signatures.py` et `function_bounds.py` ne lisent que les
  `*.cpp` de `tests/mwshc` et `units/` : les fichiers SHC (`.c` de `shc/`) n'y entrent pas.
  `match_siblings.py`, `match_units.py`, `coverage.py` et `translation_units.py` lisent leurs `@addr`
  (et `@unit-partial`, sans unité complète déclarée). `translation_units.py` n'a pas été relancé.
- **Bornes Ghidra** : `vsPausePppDaemon` fait 28 octets dans `functions.csv`, mais sa branche
  `else` (`jmp cmSwitchContext`, 8C23C9C8..8C23C9D0) est après le pool 8C23C970 ; elle n'est
  rattachée à aucune fonction.
- **Noms de pile** : `vs_ppp_stack_area` (8C51FC54) et `vs_tcpip_stack_area` (8C523C54) sont des noms
  locaux aux preuves (`@sym`), absents de `globals.csv`. Le `globals.csv` actuel nomme
  `vs_ppp_daemon_stack` en 8C523C50 (le sommet) ; un nom de base serait plus juste.
- **SCIF** : l'impasse de docs/171 (`scif`, 5 fonctions) est un bon prochain essai SHC.
- `tools/rebuild.sh` : non relancé (17 min) ; les contrôles qu'il enchaîne et qui lisent les preuves
  ont été lancés à part (§8).

## 8. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1236 as expected: 1236 failed: 0
  errors: 0` ; `recompiled 13231` ; 30 contre-épreuves ; relocations 59 293 / 60 672. Version de
  HEAD (outils d'origine, même `tests/`) : 1 231 fichiers, 13 199 fonctions, 28 contre-épreuves,
  59 249 / 60 628 ; les 1 231 lignes de résultat sont identiques.
- `python3 tools/check_proofs_symbols.py -v` : 13 196 fonctions prouvées, **0 contradiction**, 0
  exception périmée.
- `SHC_ROOT=/inexistant tools/run_proofs.sh tests/mwshc/shc/vs_sync.c` : `SKIPPED`, code 0.

## 9. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 32 (`random.seed(2026)`, `random.sample`), relues contre
`symbols/functions.csv` (adresse et nom) et recomparées (`mw_compare.py`) : **20/20** conformes
(adresse présente, nom identique ou suffixe `._nom` du nom de bibliothèque, `MATCH`). Les tailles
de `functions.csv` excluent le pool (ex. `vs_vsync_handler` 92 contre 140 octets avec le pool) ;
`vsPausePppDaemon` : voir §7.

## 10. Usage

Environ 0,35 M jetons (estimation), un peu plus d'une heure. Coût dominé par le calibrage (essais
de formes de source, balayages des 11 versions).
