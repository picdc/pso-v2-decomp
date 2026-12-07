# 231 — Phase 127, lot 5 : `sdk_text`, renommages R11b et seuil de 8 octets (US3)

_Lot `sdk_text` de la phase 127. Worktree `wt/p127-5`, branche `phase127-5`, base `bde39a03`.
2026-12-07. Brouillon : `scratch-5/` (non versionné : recensements, lignes de `proofs.csv`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| `sdk_matched` (`coverage.py --no-append`) | 4 141/4 894 | **4 608/4 894** |
| `sdk_matched_bytes_pct` | 93,46 % | **93,87 %** |
| Prouvées par R10.1 | 3 799 | 4 207 (+406 courtes ancrées, +2 renommées) |
| Prouvées par R11b | 342 | 401 (+54 courtes ancrées, +5 renommées) |
| Lignes pour `proofs.csv` | — | **467** (`scratch-5/lot5-rows.csv`) ; 0 ligne changée ; 0 disparue |
| `run_proofs.sh tests/mwshc/sdk/*.c` | 4 141/4 141 | 21 fichiers, **4 608/4 608**, 0 échec |
| `run_proofs.sh` (suite entière) | — | 1 405 fichiers, **0 échec** ; bibliothèque 4 683 |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** (aussi avec `--names` des 7 noms) |
| `check_bodies.py --check` (journal du dépôt principal + `-v` de `sdk/`) | OK | **OK** |
| `@addr` de `sdk/` disparues | — | 0 (4 141 gardées, 467 ajoutées) |
| Point fixe R10.1 → R11b → R10.1 → R11b | — | atteint au premier tour |

## 1. Renommages R11b (`malloc9`/`free9`)

### Preuve

Les six débuts 8C379C56 à 8C379D38 et le membre `syMalloc_.obj.elf` de R11b `Gnu/libshinobi.a` :

| Adresse | Ancien nom | Nouveau nom | Membre | Octets | Appelants |
|---|---|---|---|---:|---|
| 8C379C56 | `malloc9` (thunk) | `syMalloc` | R11b | 10 | 13 littéraux (jeu : `syMalloc_wrap`, THeap…) |
| 8C379C60 | `malloc9` (thunk) | `malloc` | R10.1 et R11b | 10 | 3 littéraux (8C18E428, 8C23EAEC, 8C23EBDC) |
| 8C379C6A | `malloc9` (newserv) | `syMalloc_default_malloc` | R11b | 186 | 1 : table 8C4040D4 (mot 0) |
| 8C379D24 | `free9` (thunk) | `syFree` | R11b | 10 | 12 littéraux |
| 8C379D2E | `free9` (thunk) | `free` | R11b | 10 | 3 littéraux |
| 8C379D38 | `free9` (newserv) | `syMalloc_default_free` | R11b | 154 | 1 : table 8C4040D4 (mot 1) |

- Octets identiques, relocations masquées. Chaque séquence n'apparaît qu'une fois dans l'image.
- Relocations : `_syMalloc_default_malloc` en a 7, toutes vers des sections. `.bss` +0, +4, +0x24,
  +0x28, +0x2C, +0x30 donnent 8C578208, 8C57820C, 8C57822C, 8C578230, 8C578234, 8C578238 : la base
  `.bss` du membre est 8C578208, c'est `sygMallocIFPtr` de `globals.csv` (relocation nommée déjà
  vérifiée sur `realloc`). La septième (`.data` +4) vaut 8C4040D4, la valeur de `sygMallocIFPtr`
  dans `pso-ram.bin` : l'interface par défaut `_sygMallocIF`. Pas d'`@sym` possible (relocations de
  section), aucune ne contredit `symbols/`.
- Appelants : `syMalloc` et `syFree` lisent `*sygMallocIFPtr` puis sautent par le mot 0 et le mot 4.
  La table 8C4040D4 contient {8C379C6A, 8C379D38, 8C379F98, 8C379DF0} : malloc, free, calloc,
  realloc par défaut. Les preuves anciennes déclarent déjà `void *syMalloc(unsigned long)` en
  8C379C56 et `void syFree(void *)` en 8C379D24 (`tests/mwshc/units/THeap.cpp`).
- Voisines : l'ordre du membre (`_syMalloc` 0xCE, `_malloc` 0xD8, `_syMalloc_default_malloc` 0xE2,
  `_syFree` 0x19C, `_free` 0x1A6, `_syMalloc_default_free` 0x1B0, `_syRealloc` 0x24A…) est celui de
  l'image. `syRealloc`, `realloc`, `syMalloc_default_realloc` (8C379DD2…) sont déjà prouvées par le
  même membre R11b.
- Noms tirés des seuls symboles du membre. Aucun nom des dumps.

### Où sont les noms

- `symbols/sdk-matches.csv` : **7 lignes ajoutées** (les six ci-dessus et `njFraction`, § 2), forme
  des autres lignes `sdk-exact` (bibliothèque, membre, version, variante `gnu`, taille, octets
  masqués, `certain`). `ApplySdkMatches.java` renomme les thunks (`DEFAULT`) et les noms `ANALYSIS`.
  `match_sdk_libs.py` ne les produit pas : il lit les archives Mwerks, absentes pour R11b. La note
  le dit ; un `match_sdk_libs.py` relancé les enlèverait.
- `symbols/manual-labels.txt` : **2 lignes ajoutées** (8C379C6A, 8C379D38, en `function`).
  `malloc9`/`free9` viennent de `newserv-labels.txt` (`USER_DEFINED`) : `ApplySdkMatches` ne les
  remplace pas (règle 1). `manual-labels.txt` est importé après `newserv-labels.txt` ; son nom passe
  en premier. Même mécanisme que `npc_spawn_all` (8C16DF98, `solo-enhancement-labels.txt` sur
  `qop_7D_npc_crptalk`).

Lignes exactes :

```
symbols/sdk-matches.csv  +8C379C56,syMalloc,libshinobi.a,syMalloc_.obj.elf,R11b,gnu,10,0,sdk-exact,certain,...
                         +8C379C60,malloc,libshinobi.a,syMalloc_.obj.elf,R10.1,gnu,10,0,...
                         +8C379C6A,syMalloc_default_malloc,libshinobi.a,syMalloc_.obj.elf,R11b,gnu,186,28,...
                         +8C379D24,syFree,libshinobi.a,syMalloc_.obj.elf,R11b,gnu,10,0,...
                         +8C379D2E,free,libshinobi.a,syMalloc_.obj.elf,R11b,gnu,10,0,...
                         +8C379D38,syMalloc_default_free,libshinobi.a,syMalloc_.obj.elf,R11b,gnu,154,0,...
                         +8C391198,njFraction,libninja.a,njFraction_.obj.elf,R10.1,gnu,20,8,...
symbols/manual-labels.txt +8C379C6A syMalloc_default_malloc function
                          +8C379D38 syMalloc_default_free function   (et 7 lignes de commentaire)
```

### Preuves générées avant les passes

`functions.csv` porte encore `malloc9`/`free9`/`modff_wrap` jusqu'à la passe 1.
`sdk_library_proofs.py` reçoit une option **`--names FICHIER`** (format `analysis-names.csv`) :
noms en attente superposés à `functions.csv` pour ce seul calcul (même idée que
`check_proofs_symbols.py --names`). Fichier utilisé : `scratch-5/pending-names.csv` (7 lignes).
Après les passes, le calcul sans `--names` doit redonner les mêmes fichiers. **Avant les passes,
ne relance pas `--write` sans `--names`** : les 7 tomberaient (`nom-different`).

### Borne de `_syMalloc_default_malloc` (148 contre 186)

**La borne est juste.** `functions.csv` donne `getNumAddresses()` du corps Ghidra
(`ExportFunctions.java`), pas l'étendue. Le corps va de 8C379C6A à 8C379D24. Il exclut le pool
(8C379CAC à 8C379CCB, 32 octets : `0xFF0F`, bourrage, 7 mots) et l'épilogue mort 8C379D1E à
8C379D23 (6 octets après le `bra` de 8C379D1A, jamais atteint). 148 + 32 + 6 = 186. Aucune ligne de
`function-bounds.csv` ne la porte ; rien à changer. `check_bodies.py` : OK.

## 2. Autres noms différents

| Début | Nom actuel | Nom du membre | Décision | Raison |
|---|---|---|---|---|
| 8C391198 | `modff_wrap` | `_njFraction` (libninja, R10.1 et R11b, 20 o.) | **renommé `njFraction`** | relocation nommée `_modff` → 8C12BC7C = `modff` de `functions.csv` ; `.bss` du membre → 8C58C8C0 (juste avant `_nj_screen_` 8C58C8C8 de `njglobal`) ; voisine suivante `njGenerateFogDensity` (8C3911AC) prouvée par le membre suivant de l'archive (`njFraction_` puis `njGenerateFogDensity_`, dans les deux versions) ; séquence unique dans l'image ; `modff_wrap` est un nom généré (`callgraph`, probable) ; la preuve `TWindowDD_WS_Word.cpp` déclare `float modff_wrap(float)`, même prototype que `njFraction(Float)` |
| 8C3D58E0 | `OS_RcvTskWakeup` | `_mdmCountryCodeClose` (libNexGen, 32 o.) | gardé, **prouvé** | le membre n'a que 4 octets non masqués (`rts; nop`, puis 28 octets de pool relogé) ; même rejet en 5 lieux avec R10.1 ; `mdmCountryCodeClose` est déjà en 8C2047DC. Le nom R10.1 `tcp os.obj` est maintenant prouvé par ancrage (§ 3) entre `OS_Wait` et `OS_Pause` |
| 8C3D5BEC | `PKTDRV_GetIfnum` | `__eeprom_save_complete__Fv` (libmodem, 8 o.) | gardé, **prouvé** | 4 octets utiles (`rts; mov #1,r0`), le reste est une relocation masquée ; `sdk-matches.csv` place `PKTDRV_GetIfnum` par la section entière de `pktdrv.obj` ; prouvé par ancrage (§ 3) avec `PKTDRV_Init/CanExit/Exit` |
| 8C34F818 | `mwPlySfdFinish` | `_SFMPS_Finish` (14 o.) | gardé | code sans relocation, copie ; `SFMPS_Finish` est déjà prouvé en 8C36DE2E |
| 8C35FC86, 8C37300C | `gdci_clear_handle`, `sfh_clear_buffer` | `_MPSLIB_InitErrInf` (10 o.) | gardés | idem ; `MPSLIB_InitErrInf` prouvé en 8C367DF8 |
| 8C373020 | `sfh_clear_entry` | `_SFHDS_InitFhd` (R10.1 sofdecfx, 12 o.) | gardé | autre bibliothèque que les voisines (libsofdec), code court sans relocation |
| 8C36B654 | `mwMngPreInit_wrap` | `_kmFreeFixedTextureArea` (R11b) / `_njSetFogDensity` (R10.1) | gardé | deux noms pour les mêmes octets ; la relocation nommée `_kmyFreeFixedArea` vise 8C362B98, nommé `_mwMngPreInit` : désaccord |
| 8C38B6E8, 8C3C34D0, 8C35ACAE, 8C3F6A16 | `njSetFadeColor`, `kmcalbac_null_callback`, `mwGscExecServer`, `_target_set_earth_relay__FUc` | `_mdmCountryCodeClose` (libmdmapi R10.1) | gardés | même coïncidence `rts; nop` + pool masqué |
| 8C34EB30, 8C34F4CA | `mwSfdExecDecSvrHndl`, `mwPlySetCompoMode` | même nom | non prouvés | relocation interne différente (mwSfd « 2.28PSO2B », phase 126) |
| 8C38F3A0 | `njTexMemCopy` | même nom | non prouvé | borne : membre 10 o. contre 26 |

## 3. Seuil de 8 octets (`MIN_SIZE`)

### Chiffres (474 fonctions de moins de 8 octets, même nom, identiques à l'octet)

Recensement `scratch-5/bin/short.py` et `anchor.py` (avant la règle) :

| Règle | Passent | Séquences présentes ailleurs dans l'image |
|---|---:|---:|
| Même nom seul | 474 | 331 (≥ 2 occurrences) |
| Occurrence unique dans l'image | 143 | 0 |
| ≥ 1 `@sym` d'accord | **0** | — (aucune n'a de relocation nommée) |
| Deux voisines immédiates prouvées par le même fichier | 153 | 100 |
| **Ancrage** (retenue) | **460** | 320 (140 uniques ; 151 de 2 à 9 ; 23 de 10 à 99 ; 146 ≥ 100) |

Tailles des 460 : 240 de 4 octets, 217 de 6, 3 de 2 (entrées qui tombent dans la fonction
suivante : `ADXT_StartMem`, `MPVERR_Init`, `vmsfs_c_fiber7`). 2 266 octets.

Le risque de coïncidence est réel sur les octets : `rts; nop` revient des centaines de fois. Une
règle « taille plus basse + un `@sym` » ne prend rien : ces fonctions n'ont aucune relocation.

### Règle appliquée : ancrage dans la section du membre

Une fonction du membre plus courte que 8 octets (même nom, octets identiques, aucun autre début
couvert) est prouvée si :

- du côté gauche ou droit, le premier début prouvé par le même calcul (les débuts non prouvés sont
  sautés ; un début prouvé par un autre fichier ou par un autre membre arrête la marche) est une
  fonction **du même membre et de la même section** ;
- la section placée par cette preuve (adresse − décalage de son symbole, tranche comprise) met le
  symbole court **exactement** à son adresse (table des symboles du membre) ;
- aucun côté ne contredit.

C'est la méthode `anchored` de `match_sdk_libs.py`, appliquée aux preuves. Les octets seuls ne
prouvent rien ici ; la position dans la section, fixée par une fonction de 8 octets ou plus du même
membre, prouve que le symbole du membre est à cette adresse. Une coïncidence demanderait une autre
fonction à l'endroit exact où la section liée met celle-ci, avec le même nom.

Résultat : 460 prouvées (R10.1 406, R11b 54). Restent 14 :
- `mwPlyGetBright`, `mwPlyGetBrightOfst` (8C34F320, 8C34F326) : ancrage contraire (mwSfd PSO2B
  décalé) ;
- 11 `MPVMDEC_*`/`MPVMMC_*` (8C369130 à 8C369158, `rts` de 4 octets) : aucun voisin prouvé du même
  membre ;
- `kmSetForwardClipping` (8C3C470E) : sans ancrage.

Lignes de `proofs.csv` : la note dit « moins de 8 octets : ancrée par ADDR [ADDR] (même section du
membre) ».

### Effet sur les `@sym`

109 `@sym` disparaissent des fichiers générés : ce sont des fonctions courtes maintenant étiquetées
`@addr` dans le même fichier (un symbole étiqueté ne prête plus son nom en `@sym` ; ses relocations
restent vérifiées par l'étiquette). Aucune `@addr` ne disparaît.

## Auto-contrôle (graine 2026)

20 fonctions ancrées tirées au hasard, relues sans `mw_compare.py` ni `sdk_library_proofs.py`
(`scratch-5/bin/selfcheck.py`) : membre extrait par `sh-elf-ar`, symboles par `sh-elf-objdump -t`,
section par `sh-elf-objcopy -O binary`. Octets jusqu'au symbole suivant comparés à l'image, base de
section recalculée depuis chaque ancre. **20/20** : octets identiques et ancrage d'accord.

## Points à trancher

1. **Intégrer les 467 lignes** de `scratch-5/lot5-rows.csv` dans `symbols/proofs.csv`. Les 7
   renommées portent déjà le nouveau nom en colonne 3.
2. **Passes** : `sdk-matches.csv` (+7) et `manual-labels.txt` (+2) renomment à la passe 1. Vérifier
   après la passe 1 que `functions.csv` donne bien `syMalloc`, `malloc`, `syFree`, `free` aux quatre
   thunks (`DEFAULT`). Si Ghidra garde le nom hérité, ajouter ces quatre adresses à
   `manual-labels.txt` en `function`. Puis relancer `sdk_library_proofs.py` (R10.1 puis
   `--sdk-version r11b`) **sans** `--names` : aucun fichier ne doit changer.
3. **Globales voisines** (non touchées) : le membre nomme la `.bss` : `_sygMallocIFPtr` +0 (déjà
   nommée), `_sygMallocBase` +4 (8C57820C, `malloc9_base`), `_sygMallocFreep` +0x24 (8C57822C,
   `malloc9_freep`). Le type `Malloc9Header` (`symbols/types/globals.h`) et `malloc9_heap_*`
   (8C578230 à 8C578238, `solo-enhancement`) gardent l'ancien nom. Renommer `malloc9_base` et
   `malloc9_freep` d'après le membre ?
4. **`@sym` anciens** hors de `sdk/` : `tests/mwshc/units/TWindowDD_WS_Word.cpp` (`@sym 8C391198
   modff_wrap`). Pas une contradiction (`check_proofs_symbols` ne lit que les `@addr`), mais à aligner
   si on le souhaite. Les `@sym 8C011ECC malloc9` et `8C011ED8 free9` des familles visent les
   enveloppes du jeu, pas ces fonctions.
5. **`match_sdk_libs.py`** : les 7 lignes ajoutées à la main à `sdk-matches.csv` seraient perdues si
   on le relance (il ne lit que Mwerks). Point 5 de docs/230-near-7-lot5 inchangé.

## Écarts aux consignes

- `symbols/manual-labels.txt` n'est pas un fichier de noms du kit au sens strict ; c'est le seul
  moyen sans code Java de passer devant un nom newserv `USER_DEFINED`.
- Scripts du brouillon (`short.py`, `anchor.py`, `selfcheck.py`, `mem.py`) lancés sans `-I` : ils
  importent les outils du worktree. Ils ne contiennent que mon code ; les archives du kit sont lues
  comme données.
- `check_bodies.py` a lu le journal `00-proofs.log` du dépôt principal (lecture seule) fusionné avec
  le journal `-v` de `sdk/`.

## Fichiers modifiés

- `tools/sdk_library_proofs.py` : `sym_offsets`, `OFFS`, règle d'ancrage des fonctions courtes,
  option `--names`, note « ancrée » dans `--rows`, ligne « anchored short functions » au résumé.
- `tests/mwshc/sdk/` : 12 fichiers régénérés (8 R10.1, 4 R11b) ; aucun fichier neuf ni supprimé.
- `symbols/sdk-matches.csv` (+7 lignes), `symbols/manual-labels.txt` (+9 lignes dont 7 de
  commentaire).
- Ce document.
