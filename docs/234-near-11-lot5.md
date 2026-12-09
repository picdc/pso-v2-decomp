# 234 — Phase 130, lot 5 : noms de NETSDK104 et restes de `sdk_text` (US4)

_Worktree `wt/p130-5`, branche `phase130-5`, base `739fdb25`. 2026-12-09. Brouillon durable :
`../scratch/p130/lot5/` (scripts `bin/`, tableau `table.csv`, noms
en attente `pending.csv` et `pending-all.csv`, lignes `lot5-rows.csv`, sources renommées
`renamed-sources/`, liste `shc-old-names.txt`, globales `globals-table.csv` et `globals-renames.csv`)._

## Bilan

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions NETSDK104 identiques à l'octet à un début (une seule place, ≥ 8 octets) | 1 008 lignes | idem (tableau complet) |
| Noms de bibliothèque appliqués (`sdk-exact`, `certain`) | 0 | **242** (ASK 239, DMCAST 2, PPP 1) |
| Noms déjà égaux au symbole | — | ASK 7, TCP 160, MODEM 139, PPP 111, DMCAST 11 |
| Gardés (statiques, autre bibliothèque) | — | 17 (§ 2) |
| Globales renommées d'après les sections de données (`sdk-reloc`, `certain`) | 0 | **86** (ASK 49, TCP 19, DMCAST 12, PPP 6) (§ 5) |
| `check_globals.py` (avant et après les noms de fonctions) | OK | **OK** |
| Noms de `sdk_text` corrigés ou posés | — | 3 (8C38B6E8, 8C3C1400, 8C3C14E0) |
| Relocations vérifiées par `@sym` dans `tests/mwshc/netsdk/` | 27/108 | **50/108** |
| `run_proofs.sh tests/mwshc/sdk/* tests/mwshc/netsdk/*` | — | 26 fichiers, **0 échec**, 4 774 fonctions |
| `check_proofs_symbols.py --check` (avec `--names pending-all.csv`) | 0 | **0 contradiction** |
| `netsdk_names.py --check` | — | OK |

Aucun gain de preuve : ce lot nomme. Les compteurs `shc_matched` et `sdk_matched` ne bougent pas.

## 1. Règle de nommage

Une fonction d'un module NETSDK104 identique à l'octet à un début de `functions.csv` (pool compris,
mots relogés masqués, une seule place dans l'image) **est** cette fonction du module. Son symbole est
un fait, comme les renommages R11b de la phase 127 (`malloc9` → `syMalloc_default_malloc`,
`modff_wrap` → `njFraction`, docs/231-near-8-lot5.md). Le nom appliqué est le symbole sans son `_` de
tête (convention de `api_movekh`, phase 129).

Conditions (outil `tools/netsdk_names.py`, neuf) :

- fonction de 8 octets au moins, ancre de 8 octets non masqués, une seule place ;
- début dans un îlot SHC ou dans `sdk_text` ;
- symbole C (pas `@head:`, pas de nom C++) ;
- une preuve `// @addr` de `tests/mwshc` porte l'adresse (les octets sont déjà prouvés) ;
- le nom n'est pas déjà appliqué ailleurs, ni donné à deux adresses ;
- le nom appliqué n'est pas `USER_DEFINED` / `IMPORTED` d'une autre bibliothèque (signatures CRC,
  `sdk-matches.csv`), et le module n'est pas écarté (`EXCLUDE_MODULES`, § 2) ;
- le nom des autres fichiers de noms diffère du symbole (ou il n'y en a pas).

Un nom générique (`caseD_f`), un nom descriptif d'analyse ou un nom de version voisine
(`DPD_driver_info`, R10.1) sont tous remplacés : R11b l'a fait pour des noms descriptifs. L'ancien nom
et son ancienne note restent dans la note. Les statiques sans symbole (débuts couverts à l'intérieur
d'une fonction du module, têtes `@head:`) gardent leur nom.

### Mécanisme

- `symbols/sdk-analysis-names.csv` : 228 lignes remplacées (même adresse), 14 ajoutées (les
  `caseD_xx` n'avaient pas de ligne). Provenance `sdk-exact`, confiance `certain`, note
  « symbole _x du module m de NETSDK104 LIB identique a l octet (n octets; preuve FICHIER); ancien nom
  Y (source: ancienne note); tools/netsdk_names.py ». La fin de note `; tools/netsdk_names.py` marque
  les lignes de l'outil.
- `symbols/analysis-names.csv` : 2 lignes retirées (8C23C4E8, 8C23C620). Sinon elles cachent la ligne
  de `sdk-analysis-names.csv` (`name_functions.py`, `keep`).
- `sdk-matches.csv` n'est pas touché : il déplacerait ces fonctions dans `build/src` (`gen_sources.py`
  classe par sa colonne `library`) et `match_sdk_libs.py` le régénère.
- Point fixe : `--write` recalcule les mêmes lignes après les passes (la décision ne dépend pas du
  nom appliqué pour une adresse déjà nommée par l'outil ; la note existante est gardée). `--check`
  compare le fichier au calcul.
- Essai de `name_functions.py` (fichier remis en l'état ensuite) : les 242 noms sont appliqués, aucun
  autre nom de `function-names.csv` ne change. Les noms viennent donc à la passe 1.

### Exemples

| Adresse | Nom appliqué | Nom de bibliothèque | Module | Source du nom appliqué |
|---|---|---|---|---|
| 8C1F9674 | ask_analyze | henkan | ASK `henkan` | sdk-analysis-names island-analysis probable |
| 8C1F332C | ask_connection_score | setu_point | ASK `prefer` | idem |
| 8C1F5C4E | caseD_f | api_Rstrconv | ASK `api68k` | Ghidra (nom d'outil) |
| 8C1F7A96 | ask_sjis_to_jis | sjis2jis | ASK `mean` | idem island-analysis |
| 8C1F4634 | ask_next_candidate_wrap | next_kouho | ASK `kouho` | island-analysis certain |
| 8C1F52D0 | ask_romaji_upper | ToUpper | ASK `roman` | island-analysis |
| 8C1F7422 | ask_common_prefix_len | prefix | ASK `dic_page` | island-analysis |
| 8C1FDA54 | DPD_driver_info | Pd_driver_info | PPP `pk_drv` | island-analysis (nom R10.1, autre version) |
| 8C23C4E8 | db_serial_isr_error | isr_feri | DMCAST `sh4scif_` | analysis-names analysis |
| 8C23C620 | db_serial_isr_break | isr_fbri | DMCAST `sh4scif_` | analysis-names analysis |

Tableau complet (1 008 lignes : adresse, nom appliqué, nom de bibliothèque, bibliothèque, module,
taille, source du nom appliqué, genre, décision, débuts couverts, preuves) :
`scratch/p130/lot5/table.csv` (`python3 tools/netsdk_names.py --table FICHIER`).

Genres des 242 anciens noms : 228 descriptifs (`island-analysis` 226, `analysis` 2), 14 génériques
(`caseD_xx` du module `api68k`). Aucun nom de position. 13 des renommés sont prouvés par
`netsdk104_ask.c` (les 15 de la mission moins `@head:_comkan_init` gardé et `comkan_henkan` déjà égal) ;
les autres par recompilation SHC (`tests/mwshc/shc/ask_*.c`, `ppp_pk_drv.c`, `sh4scif.c`).

Collisions : aucune avec `functions.csv` ni `globals.csv`. `prefix` et `set_num` existent comme
champs de structure dans `symbols/types` (portée de structure : sans conflit).

## 2. Gardés

| Cas | Nombre | Raison |
|---|---:|---|
| Code statique `@head:` | 8 | pas de symbole (ASK 2, PPP 4, TCP 1, MODEM 1) |
| IRC `miniutil` (`_wave_*`) | 8 | 7 sont aussi identiques au module `miniwave` de `wave.lib` (R10.1) sous `_waveMail_*`, nom déjà appliqué (CRC r11). `_wave_convert_to_internal_text` (1 420 o.) n'a d'égal que dans IRC (R10.1 et R11b : 1 484 o., différent). Les 45 autres fonctions de `miniutil` (et de `miniwave`) sont absentes de l'image : le module lié n'est aucun des deux. Noms `waveMail_` gardés (`EXCLUDE_MODULES`). |
| 8C3659E4 `_PP_OS_Disable` | 1 | même code que `SJMEM_Lock` (prouvé par R10.1) ; `PP_OS_Disable` est déjà en 8C1FE194 |

Les 401 fonctions TCP/MODEM/PPP/DMCAST restantes ont déjà le nom du symbole (R10.1, `sdk-matches.csv`,
`sdk-island`). Le cas `__PP_srandom` / `r10.libppp.a.__PP_srandom` est compté égal (préfixes `_`).

## 3. Effet sur les preuves

- **`tests/mwshc/netsdk/`** : `@sym` ajoutés là où le nom de la cible devient celui du symbole externe
  (`netsdk104_ask.c` +14, `netsdk104_ask2.c` +5 dont `_strncpy`, déjà nommé). Relocations vérifiées
  27 → 50 sur 108. Script : `scratch/p130/lot5/bin/addsym.py`.
- **Contrôle nom** (`check_proofs_symbols.py --names pending-all.csv`) : 0 contradiction. Les
  preuves de `netsdk104_ask.c` passent de `meme-role`/`role-different` à `identique`. Les 242
  `// @addr ADDR ancien_nom` des preuves SHC deviennent `role-different` (228) ou
  `preuve-generique` (14 `caseD_xx`). **Pas une contradiction** : aucune ligne à changer pour le
  contrôle. Totaux : identique 14 715 → 14 499, role-different 85 → 210.
- **`tests/mwshc/sdk/`** : inchangé (`sdk_library_proofs.py` avec et sans `--names` : mêmes comptes ;
  aucune adresse renommée n'y figure).
- **`proofs.csv`** : 242 lignes à renommer (colonne `item`) : `scratch/p130/lot5/lot5-rows.csv`
  (première colonne `action` = `remplacer`). 3 lignes de `sdk_text` (§ 4) gardent leur `item` actuel
  jusqu'aux passes (à renommer de même si l'outil d'intégration le demande : 8C38B6E8, 8C3C1400,
  8C3C14E0).
- **En-têtes** (`symbols/types`, `build/src`) : régénérés par les passes avec les nouveaux noms.

### Fichiers SHC qui citent un ancien nom (non touchés)

26 fichiers de `tests/mwshc/shc/` et `tests/mwshc/units/TWindowKeyBoardBase.cpp` (1 596 occurrences ;
liste et lignes `@addr` : `scratch/p130/lot5/shc-old-names.txt`). Renommer les `@addr` seuls ne
marche pas : le symbole de l'`@addr` est celui de l'objet compilé. Il faut renommer la fonction dans
le source. Essai fait sur des copies (`bin/rename_sources.py`, remplacement par mot entier,
`rename-map.json`) : **26 + 1 fichiers OK** (304 + 53 fonctions identiques, mêmes relocations
vérifiées qu'avant). Copies prêtes dans `scratch/p130/lot5/renamed-sources/`. Si un autre lot a
changé ces fichiers, relancer le script sur leur version finale :

```
python3 scratch/p130/lot5/bin/rename_sources.py scratch/p130/lot5/rename-map.json \
    tests/mwshc/shc/ask_*.c tests/mwshc/shc/ppp_pk_drv.c tests/mwshc/shc/sh4scif.c \
    tests/mwshc/units/TWindowKeyBoardBase.cpp
```

Les commentaires qui citent d'autres anciens noms (`ask_seg_find_words`…) sont renommés en même
temps. Les notes de `globals.csv` et des autres fichiers de `symbols/` citent encore des noms `ask_*` :
notes seulement.

## 4. Restes de `sdk_text`

### 8C38B6E8 (`njSetFadeColor` → `njsetcameradepthz_empty`)

- Déjà prouvé : tranche `_njSetCameraDepth[0x34:0x38]` de `katana_libninja.c`.
- Le membre `njSetCameraDepthZ_.obj.elf` (R10.1, Gnu et module SYSROF `ninja.lib`) n'a qu'un symbole,
  `_njSetCameraDepth` (0x38 octets). Son octet 0x34 est un `rts ; nop` après le pool : code statique
  sans symbole, sans référence.
- Le nom `njSetFadeColor` (sdk-analysis, probable) est contredit : le membre `njSetFadeColor_` fait
  28 octets et appelle `kmSetFogTableColor` ; ses 24 octets non relogés sont ceux de 8C38B6EC
  (`njSetFogColor`, prouvé). Ce n'est pas un `rts ; nop`.
- Ligne de `sdk-analysis-names.csv` remplacée : `njsetcameradepthz_empty` (probable). Borne gardée.
- 8C38B6EC : `njSetFadeColor` et `njSetFogColor` ont le même code ; l'ordre des membres ne départage
  pas. Nom `njSetFogColor` gardé (appelé avec `njSetFogDensity` et `njSetFogTable`).

### 8C3C1400 et 8C3C14E0 (statiques de `fballoc`)

- Déjà prouvés : tranches `_kmiFBGarbageCollect[0x1792:0x1872]` et `[0x1872:0x18F0]`.
- **Débuts prouvés** : chacun suit un `rts`, un pool et des `nop` d'alignement (code jamais atteint
  par chute). Prologue complet (r8 à r14 et PR pour le premier). Le membre `fballoc_kamui_lib_` n'a
  que des symboles globaux ; ses 24 relocations vers PSG visent d'autres offsets (0x12D2, 0x14AA,
  0x15EC, 0x1800, 0x18C0, 0x18FC, 0x1A40, 0x1A6C, 0x1C20, 0x1CCC, 0x2240, 0x2368, 0x23C0, 0x23E6,
  0x23F8, 0x25BE, 0x25E0, 0xF6C) ; aucun `bsr`/`bra` n'y va (PSG+0x2460 et +0x2540). Ce sont deux
  fonctions statiques jamais appelées (SHC les émet quand même). Les lignes `bounds-fix` restent
  `probable` dans `function-bounds.csv` (règle `prologue`) : passer en `certain` demanderait une
  entrée `MANUAL` de `function_bounds.py`, hors de mes fichiers.
- Noms posés (`sdk-analysis`, probable ; ils étaient `FUN_`) :
  - 8C3C1400 `fballoc_find_best_block` : parcourt la liste n (8C4107F8 + n × 0x14), garde le plus
    petit bloc libre de taille au moins r5 dont le format (`texsubs_find_block`, `& 0xF000`) est celui
    de `*r6` ;
  - 8C3C14E0 `fballoc_find_aligned_range` : arrondit la taille à 32, cherche une position alignée sur
    32 libre dans la liste 8C410800 (`fballoc_find_free_block`) ou rend −1.

### Les 8 fonctions où `Hitachi/*.lib` et `Gnu/lib*.a` de R10.1 diffèrent

Script `bin/validate8.py` (toutes les `Hitachi/*.lib` de R10.1 contre `Gnu/lib*.a`, puis recherche
de chaque version dans l'image, mots relogés masqués) :

| Bibliothèque | Module | Fonction | Hitachi | Gnu | Dans l'image |
|---|---|---|---:|---:|---|
| kamui2, kamui2_d | `kmyDMAWork_kmydma_lib_` | `_kmyDMAGlobal` | 8 192 | 588 | ni l'une ni l'autre |
| sh4nlfzn, sh4nlfzz | `r_poad` | `__poad` | 64 | (pas de symbole ELF) | non |
| idem | `r_posd` | `__posd` | 64 | idem | non |
| idem | `r_poss` | `__poss` | 48 | idem | non |

- `_kmyDMAGlobal` est une zone de données dans une section de code (étendue jusqu'à la fin de la
  section dans SYSROF) : pas une fonction. Aucune adresse de `functions.csv` ni de `globals.csv`.
- `__poad`, `__posd`, `__poss` (aides de la libc SHC) : absentes de l'image dans les deux versions.
- **Aucune des 8 n'est dans l'image** : rien à prouver, rien à trancher pour la version.

## 5. Globales (demande du coordinateur)

Même méthode que `sygMallocBase` (phase 128, docs/232-near-9-lot5.md) : les relocations vers une
section de données (`@sec:B`, `C`, `D`) des fonctions identiques à l'octet (§ 1, toutes les
bibliothèques) donnent la base de la section : mot de l'image moins l'addende en place. Le symbole de
la section à l'offset v est en base + v. Script `bin/globals.py` (tableau `globals-table.csv`, 218
symboles de 42 sections placés), renommage `bin/rename_globals.py` (`globals-renames.csv`).

Règle : section placée par au moins une relocation, **toutes les relocations d'accord** sur la base ;
symbole au début exact d'une ligne de `globals.csv` de provenance `analysis` ; nom = symbole sans son
`_` de tête. Provenance `sdk-reloc`, confiance `certain` ; l'ancienne note est gardée, suivie de la
preuve et de « ancien nom X (analysis probable) ». Type inchangé.

| Bibliothèque | Renommées | Exemples |
|---|---:|---|
| ASK | 49 | 8C5009E0 `ask_dic_file` → `dic_fd` (B, 18 relocations) ; 8C500AA0 `ask_segment_table` → `hchar` ; 8C294AD8 `ask_ascii_to_jis_table` → `asc2jis` (C) |
| TCP | 19 | 8C5B98E0 `ip_route_table` → `route_table` ; 8C410D48 `tcp_timer_task_busy` → `TcpTaskCount` (D) |
| DMCAST | 12 | 8C51D900 `scif_rx_irq_count` → `frxi_count` (B, 46 relocations) ; 8C51D944 `scif_init_data_8C51D944` → `scif_break` |
| PPP | 6 | 8C50D505 `ppp_tx_trace_buffer` → `txTraceBuf` ; 8C513A2C `ppp_info_block` → `_ppp_info` ; les trois de `pppapi` ci-dessous |

**`pppapi` (lot 3)** : la section D n'est référencée que par `ppp_is_abort`, `ppp_open_sub` et
`ppp_close_sub`, aucune identique. `ppp_is_abort` (8C1FF362) ne diffère que de 2 octets de code : ses
6 relocations D donnent toutes la base 8C337F48 ; les 5 relocations D du pool de `ppp_open_sub` aussi.
Les 5 autres symboles de D sont déjà nommés à la bonne place (`PPP_ConnectionStatus` +0,
`PPP_OpenRequest` +4, `PPP_CloseRequest` +8, `PPP_Executing` +0xC, `PPP_ComUsing` +0x14). Donc :

| Adresse | Ancien nom | Nouveau nom | Offset |
|---|---|---|---|
| 8C337F58 | ppp_ctx_state | PPP_LastError | D+0x10 |
| 8C337F60 | ppp_open_start_time | PPP_GeneralTimeOut | D+0x18 |
| 8C337F64 | ppp_open_active | PPP_TcpUped | D+0x1C |

Gardés ou non traités :

- 8C5D4A2C `pCallbackTx` (`sdk-reloc` de R10.1) contre `_pCallback` (MODEM `dte_vxd`, base d'accord
  sur 14 relocations) : nom d'une autre version, provenance non `analysis` ; à trancher.
- MODEM `roc_k56` (BSG) : bases en désaccord (relocations d'octets) ; plusieurs noms `sdk-reloc`
  semblent décalés d'un octet (8C5D6346 `handshake_status` contre `_volume_state` en NETSDK104…) :
  non touché, à revoir.
- 66 symboles placés sans ligne dans `globals.csv` (`_cur_kh`, `_mcb_page_size`…) : pas ajoutés (pas
  de demande).
- Types : quelques types d'analyse débordent sur le symbole suivant du module (8C4F4148 `char[84]`
  pour 80 octets ; 8C4F419C `u32[4]`, 8C4F4094 `u32[13]`, 8C4FCD00 `u32[3]`, 8C51D910 `u32[4]`,
  8C4055BC `u32[19]` pour 4 à 48 octets). Liste : colonnes de `globals-table.csv`. Non changés.

**Notes des globales et noms de fonctions** : 76 notes de `globals.csv` citent 375 fois un ancien nom
de fonction ASK. `check_globals.py` tourne en début de passe, avec le `functions.csv` de la passe
précédente, et compte ces noms comme ancrage de code : avec les seuls noms nouveaux, 9 globales ASK
(`ask_romaji_table`…) perdent leur ancrage (erreur « fait tire des seuls dumps patches »). Les notes
portent donc « nouveau (ex ancien) » : `check_globals` est OK avec l'ancien `functions.csv` et avec le
nouveau (essai sur une copie remise en l'état).

Les `@sym` des preuves SHC qui nomment ces globales gardent leur nom d'objet (sans effet sur le
contrôle). Liste des fichiers : ceux du § 3, plus `ppp_pppapi.c`.

## Auto-contrôle (graine 2026)

20 renommages tirés au hasard (`bin/selfcheck.py`, marche brute des enregistrements SYSROF, sans
`sysrof.py` ni `mw_compare.py`) : **20/20** identiques à l'image au nom de bibliothèque appliqué
(dont `_kh_mergesort` 576 o., `_api_allfix`, `_set_num` 386 o.).

## Points à trancher

1. **Règle** : nom de bibliothèque pour tout nom descriptif (242), comme R11b. Les noms japonais
   romanisés (`henkan`, `setu_point`, `kh_mergesort`) remplacent des noms lisibles (`ask_analyze`…) ;
   l'ancien nom reste dans la note.
2. **Sources SHC** : renommer les 27 fichiers (§ 3, script et copies prêts) ou garder les anciens noms
   (`role-different`, sans contradiction).
3. **IRC** : noms `waveMail_` gardés ; `waveMail_convert_to_internal_text` (8C238FEA) n'a d'égal que
   `_wave_convert_to_internal_text` d'IRC.
4. `proofs.csv` : 242 lignes renommées (`lot5-rows.csv`).
5. `function-bounds.csv` : 8C3C1400 et 8C3C14E0 prouvés débuts ; confiance `certain` possible par
   `MANUAL`.
6. Globales : 86 renommées ; `pCallbackTx` et la section BSG de `roc_k56` à revoir ; 66 symboles
   placés sans ligne.

## Écarts

- Un `pkill -f -n 'bin/validate8.py'` (motif étroit, mon script) a tué une boucle d'attente à la place
  du script ; le script a ensuite été arrêté par PID. Aucun autre processus touché.
- `functions.csv` et `function-names.csv` ont servi à des essais (copies remises en l'état) : ils ne
  sont pas modifiés. Les noms viennent à la passe 1 par `name_functions.py`.

## Fichiers modifiés

- Neuf : `tools/netsdk_names.py`, ce document.
- `symbols/sdk-analysis-names.csv` (242 lignes de l'outil, 3 de `sdk_text`),
  `symbols/analysis-names.csv` (−2), `symbols/globals.csv` (86 renommées ; notes de 76 lignes :
  « nouveau (ex ancien) » pour les noms de fonctions).
- `tests/mwshc/netsdk/netsdk104_ask.c`, `netsdk104_ask2.c` (`@sym` seulement).
- Pas touché : `tests/mwshc/shc/`, `tests/mwshc/units/`, `functions.csv`, `function-names.csv`,
  `sdk-matches.csv`, `tools/match_sdk_libs.py`, `tools/sdk_library_proofs.py`. Aucun pattern pour
  docs/45 (pas de recompilation). Aucune variante, aucun `permute.py`.
