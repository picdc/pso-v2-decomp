# 239 — Phase 135, lot 4 : bornes de `functions.csv` et restes du jeu (US4)

_Worktree `wt/p135-4`, branche `phase135-4`. 2026-12-11. Brouillon durable :
`../scratch/p135/lot4/` (scripts `bin/`, journaux `rebuild1.log` à
`rebuild4.log`, copies de `functions.csv`, `shc-tags.patch`, auto-contrôle `selfcheck.txt`)._

## Bilan

| Mesure | Début (fin de phase 134) | Après (passe 2) |
|---|---:|---:|
| Fonctions | 20 066 | **20 080** (+5 `sdk_text`, +9 îlots SHC) |
| Jeu recompilé (`matched`) | 13 885 | **13 886** (+1 : 8C010000) |
| `handwritten_asm` | 3 | **2** |
| `sdk_matched` | 4 752/4 912 | **4 756/4 917** (+4 prouvées sur 5 débuts nouveaux) |
| `sdk_equiv` | 79 | 79 (`gdFsReadWG` reste, tranche [0x0:0x3E]) |
| `shc_matched` | 1 148/1 177 | 1 148/1 188 (+9 débuts SHC, +2 fonctions reclassées) ; **1 157/1 188 avec `shc-tags.patch`** |
| Recouvrements de taille (`sdk_text`, îlots) | 2 | **0** |
| Contradictions / `check_bodies` / `sdk_equiv --check` | 0 / OK / OK | **0 / OK / OK** |
| Décompilation | 0 échec | 0 échec (20 080 fonctions) |
| Auto-contrôle (graine 2026) | — | **20/20** |

Trois passes de reconstruction dans le worktree (sans `PSO_LOCAL_INPUTS` ni `GHIDRA`, Ghidra 12.1.2).
La passe 1 a échoué sur `sdk_equiv --check` (tranche de `gdFsReadWG` raccourcie par les nouveaux débuts :
`.equiv` régénéré). Les passes 2 à 4 sont vertes ; point fixe à la passe 4 (§ 6).

Gains réels : `program_entry_start` 8C010000 prouvé (code du kit) ; `njTexMemCopy` 8C38F3A0 et trois
statiques de `gdctl_` prouvés par la bibliothèque ; 14 débuts ajoutés ; une règle de bornes nouvelle
(`trim`). Aucune variante écrite, aucun `permute.py`.

## 1. Partie A.1 : taille de `njTexMemCopy`

### 1.1 D'où vient la taille

`functions.csv` est écrit par `tools/ghidra/ExportFunctions.java` : `size = f.getBody().getNumAddresses()`.
C'est le **nombre d'adresses du corps Ghidra**, pas une étendue. Aucun fichier d'override de `symbols/` ne
donnait cette taille.

Le membre `njTexMemCopy_.obj` (assembleur, libninja R10.1) chaîne ses étiquettes :
`njTexMemCopy` (10 octets) teste l'alignement et tombe par `bf` non pris dans `njTexMemCopy32`. Son `bf`
vise 8C38F3D4, une tête `tst #15,r0 ; bf` rangée après le `rts` de `njTexMemCopy32`. Cette tête vise la
suivante, et ainsi de suite (8C38F3F2, 8C38F40A, 8C38F41E). Ghidra suit ces `bf` depuis l'entrée et met les
quatre têtes de 4 octets dans le corps de `njTexMemCopy` : 10 + 16 = 26. Aucune autre fonction ne les
contient, car chaque voisine finit par `rts` juste avant.

Même forme dans l'îlot `hitachi_libc` : `_slow_strcmp1` 8C12C400 (8 octets) tombe dans `_quick_strcmp1` ;
son `bf` vise la boucle d'octets 8C12C474 (52 octets, après le `rts` mort 8C12C46E) : 60 au lieu de 8.

### 1.2 Correction à la source

Action nouvelle `trim` dans `symbols/function-bounds.csv` :

- `tools/function_bounds.py` : table `TRIM_STARTS` (adresse → début suivant), lignes `trim` forcées comme
  `PATCHED_STARTS`. `--check` vérifie sur l'image (`trim_problem`) : un `bt`/`bf` juste avant le début
  suivant, et chaque cible de la chaîne (`tst #imm,r0 ; bt/bf` suivis) au-delà du début suivant, juste après
  une fin de fonction. Docstring : règle `trim`.
- `tools/ghidra/ApplyBounds.java` : en passe `post`, après les `create`/`split`, le corps devient
  [adresse, début suivant). Chaque plage coupée va à la fonction dont l'entrée est la dernière avant elle
  (portée du symbole dans le membre). Refus si cette fonction est la fonction bornée.

Effet (passe 1, journal `03-vtables-sdk.log`) : « corps de FUN_8c12c400 borne a 8 octets (1 plages
rendues) », « corps de FUN_8c38f3a0 borne a 10 octets (4 plages rendues) ». Tailles obtenues :

| Fonction | Avant | Après | Membre du kit |
|---|---:|---:|---:|
| `njTexMemCopy` 8C38F3A0 | 26 | **10** | 10 |
| `njTexMemCopy32` | 42 | 46 | 46 |
| `njTexMemCopy16` | 26 | 30 | 30 |
| `njTexMemCopy8` | 20 | 24 | 24 |
| `njTexMemCopy4` | 16 | 20 | 20 |
| `_slow_strcmp1` 8C12C400 | 60 | **8** | 8 |
| `_quick_strcmp1` 8C12C408 | 102 | 154 | 160 (dont 6 morts) |

`build/decomp` ne change que dans les en-têtes de taille. Le code décompilé de `njTexMemCopy` est le même
(le décompilateur suit le flot, pas le corps).

Conséquence : `tools/sdk_library_proofs.py --write` prouve `njTexMemCopy` (`@sym` devenu `@addr` dans
`tests/mwshc/sdk/katana_libninja.c`, 10 octets MATCH). Le `bf` vers `njTexMemCopy32`+0x2A est relatif au PC,
sans relocation : il se compare à l'octet.

## 2. Partie A.2 : débuts manquants nommés par la mission

### 2.1 8C37577E (et 8C375798) : deux statiques de `gdfs_`

- 8C37577E suit `rts ; nop` (8C37577A). Son adresse est le littéral 8C3758EC, chargé dans r5 en 8C375834
  avant `jsr syChainAddHandler` (8C378B04) par `gdfs_mount_disc` : un rappel d'interruption.
- **8C375798**, non signalé par docs/238, est le second : littéral 8C3758E4 chargé dans r5 en 8C37581E,
  même appel. Il suit `jmp @r3 ; nop` (8C375794).
- Dans le membre `gdfs_` (R10.1), ce sont `_gdFsReadWG`+0x3E et +0x58 ; `gdfs_dirrec_set_current` suit à
  +0x78.
- Mécanisme : liste `MANUAL` de `tools/function_bounds.py` (règle `manual` : en `sdk_text`, les règles
  `pool` et `data` sont coupées). Noms : `gdfs_dma_end_handler` (appel terminal de `gdGdcG1DmaEnd` avec les
  champs +0x2C/+0x30 de la poignée, ou 0/0) et `gdfs_server_handler` (appel terminal de `gdFsExecServerG`
  sauf si le champ +0x20 vaut 1), lignes `island-analysis` de `sdk-analysis-names.csv`.
- `sdk_equiv` : `gdFsReadWG` reste acceptée, sur la tranche [0x0:0x3E] (la plage `nonlu` disparaît).
  `tests/mwshc/sdk/equiv_katana_shinobi.equiv` régénéré (`--write`).

### 2.2 8C3DD114 à 8C3DD16C : pas du code, un pool partagé

Chaque mot de la zone est lu par un `mov.l`/`mov.w @(disp,PC)` (`bin/pcrefs.py`) : `ETD_MadisonInit`
(8C3DD066 à 8C3DD0A6), `ETD_PciInit` (8C3DD0B6 à 8C3DD104) et 8C3DCFF0. Valeurs : registres A1001xxx, masques,
0x8C3DCB40. C'est le pool commun du module (le membre R11b de `ETD_PciInit` fait 0xB8 = 0x60 de code + ce
pool). Le désassemblage linéaire le lit comme des `bra`. **Aucun début à ajouter.** docs/238 § 5.2 se
corrige ainsi.

## 3. Partie A.3 : balayage

Scripts `bin/sweep.py` (recouvrements et trous), `bin/sweep2.py` (adresses référencées hors de toute
étendue, après une fin de fonction), `bin/sweep3.py` (mots qui visent l'intérieur d'une étendue). Zones :
`sdk_text` hors MAINANA, îlots SHC de `translation-units.csv` (`access_ppp_tcp`, `dricas_auth`,
`hitachi_libc`, `scif`, `shc_misc_*`). Un seul balayage de chaque sorte sur toutes les fonctions (hors
plafond « 300 », compté à part).

### 3.1 Corrigés (sûrs)

| Adresse | Nature | Preuve | Mécanisme |
|---|---|---|---|
| 8C38F3A0, 8C12C400 | recouvrement de taille | § 1 | `trim` |
| 8C37577E, 8C375798 | statiques `gdfs_` | littéraux de rappel (§ 2.1) | `MANUAL` + noms |
| 8C3752AC, 8C3752B2, 8C3753EC | statiques `gdctl_` | entrées 5, 6 et 17 de la table d'interface 8C403C18 ; relocations CSG→PSG+0x1C4, +0x1CA, +0x304 du membre R11b `gdctl_` (section égale à ses 13 relocations près) | `MANUAL` + noms `gdctl_read_abort`, `gdctl_req_cmd_1b`, `gdctl_reset` ; tranches `@head:_gdFsGetGdDcf[…]` découpées dans `katana_r11b_libshinobi.c` (MATCH) |
| 8C22FC4A, 8C22FD84, 8C233D52, 8C235682, 8C238EF4, 8C238F1C, 8C238F20, 8C238F34, 8C239A6C | fonctions SHC écrites dans `tests/mwshc/shc/` mais non étiquetées (« absente de functions.csv ») | copie des fichiers avec `// @addr` : 9 MATCH (`mw_compare.py`) | `MANUAL` + noms de la source ; étiquettes dans `shc-tags.patch` (fichiers du lot 3) |
| 8C238F10 | faux début créé par Ghidra (cible du `bra` d'entrée de 8C238EF4, rotation de boucle) | règle `thunk` existante | ligne `delete` produite par `function_bounds.py` après la passe 1 |

Les trois `gdctl_` sont prouvées par la bibliothèque dès la passe 1 (+3 `sdk_matched`).

### 3.2 Examinés, laissés (pas des débuts)

| Adresse | Pourquoi |
|---|---|
| 8C3596DA, 8C35959A (`ADXF_Ocbi`) ; 8C37840E, 8C37865E, 8C3788AE, 8C3782B2, 8C378502, 8C378752 (`syCacheOCBI/OCBP/OCWB`) ; 8C37B568 (`syHwCacheFinish`) | étiquettes internes d'assembleur prouvé : saut lointain vers la suite du code (souvent par P2, `or 0xA0000000`) |
| 8C12C2AC (`_quick_mvn`) | cible de sa table de saut interne |
| 8C38631C (`syFbrSwitchToFiber_ISR_START`) | `jmp` vers l'instruction suivante (vidage du pipeline) |
| 8C37EA64 | mot de données (vaut 8C37EA68), pas du code |
| 8C401BC4, 8C4052E4, 8C405444 | zone de données après le code de `sdk_text` |
| 8C3797F0, 8C379844 | code mort dans l'étendue prouvée de `syIntExpISRBottom[0x0:0x26]` et de `syIntISRRTE` |
| 8C2385A0 | suite du prologue patché de `UA_Query` (ligne `delete` existante) |
| 2 181 adresses après une fin, sans aucune référence | non classées : surtout du code après un `rts` anticipé ou des données ; 4 seulement ont un prologue strict (les trois ci-dessus et 8C22FC4A, traité). Aucune preuve de début |

### 3.3 Restes du balayage

Après la passe 2, `bin/sweep.py … over` ne trouve plus aucun recouvrement dans les zones.

## 4. Partie A.4 : passes de reconstruction

| Passe | Résultat | Notes |
|---|---|---|
| 1 | `sdk_equiv --check` en échec (`exit 1`) ; 0 contradiction ; `check_bodies` OK | lancée avant une partie des modifications de noms ; `.equiv` à régénérer ; faux début 8C238F10 |
| 2 | **tout vert** (`exit 0`) | 20 080 fonctions, 0 échec de décompilation, 0 contradiction, `check_bodies` OK, `sdk_equiv` OK |
| 3 | tout vert | signatures retardées d'une passe |
| 4 | tout vert | **point fixe** (md5 identique à la passe 3) |

Comptes (ligne `rebuild` de la passe 2) : `functions 20080`, `named 20055`, `matched 13886` (98,84 %),
`units_complete 1174`, `shc_matched 1148/1188` (92,42 %), `sdk_matched 4756/4917` (96,77 %),
`handwritten_asm 2`, `sdk_equiv 79/4917`. `symbols/coverage-history.csv` est remis à l'état du dépôt.

## 5. Partie B : les 5 fonctions du jeu non prouvées hors `near`

| Fonction | Verdict | Preuve | Suite |
|---|---|---|---|
| 8C010000 `program_entry_start` (32) | **code du Katana SDK**, pas du jeu ni du C | octets identiques à l'étiquette `_START_SYS` de `strt1.obj` (source `strt1cw.c`), section **de données** `DSGLH` de 0x40 octets ; seule relocation `__INIT` (8C34D788) vérifiée. Mêmes octets en R10.1 Gnu et Mwerks, R11b Gnu | **prouvée** : `tests/mwshc/units/startup_strt1.c` (`// @addr 8C010000 @data:_START_SYS`) ; ligne retirée de `handwritten-asm.csv` |
| 8C078B28 `prs_decompress` (148) | assembleur à la main | `dt r7 ; bf.s ; shlr r6` puis `bt` qui lit le T du `shlr` après la jonction ; `rotcl r0` (T comme bit de donnée) ; compteur `mov #9` et octets sans `extu.b` (P8.3162). Aucun membre du kit ni de NETSDK104 n'a ces octets | reste dans `handwritten-asm.csv` |
| 8C21A4C0 `system_restore_bios_vectors_disabled` (56) | assembleur à la main | `clrt` à la place de la comparaison, puis `bf` toujours pris ; `r1` chargé puis jamais lu ; `ocbp` en boucle (P1.9). Rien dans le kit | reste dans `handwritten-asm.csv` |
| 8C22F498 `mp_add` (152) | **fonction SHC** de l'îlot `dricas_auth` | objet des grands entiers (8C22F498 à 8C22F586 puis `ssl_bn_carry_inc`) ; retenue par `cmp/hs ; movt ; add #-1 ; neg` ; `near` 22 octets dans `tests/mwshc/shc/dricas_bn_add.c` (taille exacte, registres) | îlot étendu (ci-dessous) ; pas de nouvel essai |
| 8C22F530 `mp_add_word` (86) | **fonction SHC**, même objet | `near` 20 octets, même fichier | idem |

### 5.1 `program_entry_start` : pourquoi on la croyait sans source

docs/227-near-4-lot6.md concluait « strt1.obj ne contient aucun code ». C'est vrai de ses sections
exécutables : le code est dans `DSGLH` (drapeaux `WA`). `tools/mw_compare.py` ne prenait que les symboles
FUNC et les étiquettes NOTYPE de sections exécutables. Ajout (`parse_object(…, data_labels=True)`, appelé
seulement par `library_members`) : une étiquette globale NOTYPE d'une section PROGBITS non exécutable devient
le pseudo-symbole `@data:<étiquette>`, de l'étiquette à la suivante ou à la fin de la section. Il ne sert que si
une étiquette `@addr` le nomme ; `sdk_library_proofs.py` n'est pas touché. La preuve couvre 0x40 octets
(code, pool, chaîne « Lib Handle Start ») ; 8C010080 est la fonction suivante.

### 5.2 `mp_add`, `mp_add_word` : classement

Ces deux fonctions SHC étaient comptées dans le jeu parce que la règle `range:` de `dricas_auth` dans
`symbols/source-layout.csv` commençait en 8C22F586. Le fichier de test le disait depuis la phase 105
(« rattachées à tort à l'unité mwshc offline_quest »). Règle étendue à **8C22F498** (note « phase 135
docs/239 »). Effets : le trou `offline_quest` devient 8C22F434-8C22F460 ; `build/src` déplace les deux
fonctions dans `third_party/dricas_auth.c` ; elles comptent désormais dans `shc_matched` (non prouvées).

Pas de nouvel essai C : dix phases d'essais (docs/209, 224, 228, 230, 236), dont des `permute.py` de 7 à
20 minutes, butent sur l'allocation des registres. Le lot 3 a les fichiers SHC.

### 5.3 Fonctions du jeu non prouvées hors `near` : 5 → 2

Il ne reste que les deux assembleurs à la main, listés dans `handwritten-asm.csv`.

## 6. Point fixe (passes 3 et 4)

- Passe 3 : tout vert ; seuls `signatures.csv` et `analysis-signatures.csv` changent (signatures des neuf
  fonctions SHC nouvelles et nombres d'appelants de `ssl_bn_free`, `ssl_free`, `waveMail_strncmp_nocase`) :
  `infer_signatures.py` lit le `build/decomp` de la passe précédente, effet retardé d'une passe.
- Passe 4 : tout vert, **md5 de `symbols/` (hors `coverage-history.csv`) identique à la passe 3** : point fixe
  (`9f1891f8…`). Comptes inchangés depuis la passe 2.
- Quatre passes au lieu de trois : la passe 1 a été lancée avant la fin des modifications (noms, `.equiv`).

## 7. Patterns (docs/45)

- **P8.3160** : point d'entrée 8C010000 = `_START_SYS` de strt1.obj dans une section de données ; `@data:`.
- **P8.3161** : assembleur à étiquettes chaînées ; le corps Ghidra compte les queues des voisines ; `trim`.
- **P8.3162** : T porté à travers une jonction et `rotcl` : assembleur écrit à la main.

## 8. Points à trancher

1. **`shc-tags.patch`** (brouillon) : 9 étiquettes `// @addr` à poser dans `dricas_bn_base.c`,
   `dricas_random.c`, `dricas_ssl_setup.c` et `dricas_miniwave.c` (fichiers du lot 3). Vérifiées MATCH sur
   copie. Sans elles, les 9 débuts ajoutés restent non prouvés (`shc_matched` 1 148/1 188 ; avec :
   1 157/1 188). `git apply --check` passe sur la base. Les lignes `MANUAL` peuvent rester (redondantes avec
   la règle `proof` une fois les étiquettes posées).
2. **`tools/mw_compare.py`** n'est attribué à aucun lot : changement limité (`@data:`), à relire.
3. **`source-layout.csv`** : bornes de `dricas_auth` (§ 5.2) ; changer le classement du jeu est un choix
   d'intégration.
4. **Nom de 8C010000** : `program_entry_start` gardé. Le nom du kit est `_START_SYS` ; le reprendre
   demanderait une ligne de nom de provenance kit (non faite).
5. `tools/sdk_library_proofs.py --write` ajoute aussi `@sym 8C5B98E0 _route_table` et `@sym 8C5CF970
   _tcp_que_tbl` à `katana_libtcp.c` (globales nommées après la dernière génération). Sans rapport avec ce
   lot : non versé.
6. `README.md` est réécrit par `progress.py --readme` pendant les passes : à reprendre à l'intégration.

## Auto-contrôle (graine 2026)

`bin/selfcheck.py` tire 20 éléments parmi les sorties du lot (lignes de `function-bounds.csv` de la phase,
lignes de noms, preuve de 8C010000, borne de `dricas_auth`) et les relit sur l'image et les symboles
régénérés : début présent après une fin, mot de référence trouvé, nom appliqué, taille bornée au début
suivant, `mw_compare` MATCH. Résultat **20/20** (`selfcheck.txt`).

## Écarts aux règles

- Aucune variante, aucun `permute.py`. Trois balayages de script sur toutes les fonctions des zones
  (plus de 300), comptés à part.
- `tests/mwshc/sdk/` (généré) touché par les régénérations qui découlent des bornes : `katana_libninja.c`,
  `katana_r11b_libshinobi.c`, `equiv_katana_shinobi.equiv`.
- `symbols/` : en plus des fichiers de bornes, `sdk-analysis-names.csv` (noms des débuts),
  `handwritten-asm.csv` et `source-layout.csv` (Partie B), et les fichiers régénérés par les passes.

## Fichiers modifiés

- `tools/function_bounds.py` (`MANUAL` +14, `TRIM_STARTS`, `trim_problem`, contrôle), `tools/ghidra/ApplyBounds.java`
  (action `trim`), `tools/mw_compare.py` (`@data:`).
- `symbols/function-bounds.csv` (+17 lignes), `symbols/sdk-analysis-names.csv` (+14), `symbols/handwritten-asm.csv`
  (−1), `symbols/source-layout.csv` (borne de `dricas_auth`) ; régénérés : `functions.csv`, `function-names.csv`,
  `translation-units.csv` et les autres sorties des passes.
- `tests/mwshc/units/startup_strt1.c` (nouveau) ; `tests/mwshc/sdk/katana_libninja.c`,
  `katana_r11b_libshinobi.c`, `equiv_katana_shinobi.equiv` (régénérés).
- `docs/45-codegen-patterns.md` (P8.3160 à P8.3162), ce document.
- `build/decomp`, `build/src`, `README.md` : régénérés par les passes.
