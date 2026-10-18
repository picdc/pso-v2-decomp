# 63 — Îlots SHC et zone SDK : intégration des propositions de [61] (phase 14, US2)

_2026-10-18. Sous-agent US2 de la phase 14. Suite de [61](61-kochise-docs.md), [16](16-sdk-libraries.md),
[39](39-sdk-residue.md) et [59](59-bounds-units-names.md). Copie Ghidra : `build/ghidra-p14-2`._

## 0. Résumé

| Résultat | Valeur |
|---|---|
| Méthode d'appariement par instruction ([45] P1.11) | **générateur** : `tools/match_sdk_libs.py --islands` ; sortie figée dans `symbols/sdk-analysis-names.csv` (provenance `sdk-island`) |
| Lignes `sdk-island` générées | **96** (toutes `probable`) : sémantique 44, relocation 16, cible de branchement 13, code identique dans l'ordre 10, ancrage 8, trou 4, talon 1 |
| Lignes à la main (non regénérables) | 10 (`sdk-analysis`) : 5 statiques de `md5c.c`, 2 alignements `probable`, 3 `speculative` |
| Propositions de [61] (91 noms) | 89 reprises à l'identique, **1 corrigée** (`waveMail_kanji_first_byte`), 1 écartée (`free`, décision) |
| Noms nouveaux par rapport à [61] | 16 (`PP_Com_ioctl`, `PP_ComInitialize`, `ntInfInit`, 13 `waveMail_*`) |
| **Noms d'îlots appliqués après reconstruction** (copie Ghidra) | **100** sur 103 applicables (objectif SC-002 : ≥ 80) ; les 3 manquants sont `scif_*` (§6) |
| Débuts de fonction | règle `island` de `tools/function_bounds.py` : 14 lignes (les 7 de [61] et 7 nouveaux) ; `--check` à 0 |
| Variables | 24 dans `symbols/globals.csv` (provenance `sdk-island`) ; `check_globals` à 0 |
| Zone SDK | `match_sdk_libs.py --extra` (R11b, SEGA Library 2.00J) : **368 lignes exactes** ajoutées à `sdk-matches.csv` |
| Contradictions de [61] (10) | 4 remplacées par le nom exact, 6 écartées (`malloc9`/`free9`, décision) ; 0 contradiction CRC, `sdk-crc-overrides.txt` inchangé |
| `shc_misc` | début avancé de 8C23C698 à **8C23C08C** (`symbols/source-layout.csv`) |
| Contrôles | `function_bounds --check` OK, `check_globals` OK, `run_proofs.sh` 444/444, `gen_sources --check` OK (vers le scratchpad) |
| Point fixe (copie Ghidra) | passage 3 identique au passage 2 (20 010 fonctions) |
| Auto-contrôle (20 tirages, graine 2026) | 19 solides, 1 faible (déjà `speculative`, jamais appliqué) |

## 1. Le générateur des îlots

### 1.1 Où et comment

`python3 -I tools/match_sdk_libs.py --islands` lit les bibliothèques réseau de R10.1 et de R11b
(`ppp`, `tcp`, `dns`, `socket`, `mdmapi`, `dmcast`, `nt_utl`, `isp_info`, `wave`, `wavemail`, `netuu`,
`pwnet`, `nt_UtlSet`, `transport` ; variante Mwerks). Les îlots sont les règles `range:` de
`symbols/source-layout.csv` vers `third_party/`, libc Hitachi exceptée.

Le mode réécrit le bloc des lignes `sdk-island` de `symbols/sdk-analysis-names.csv`. Les autres
lignes ne bougent pas. Une ligne à la main à la même adresse masque la ligne générée.

- Les bibliothèques sont hors dépôt (`../misc/`). Le pipeline (`tools/rebuild.sh`) ne lance jamais
  ce mode : il lit le CSV versionné. La reconstruction est donc la même sans `../misc`.
- `--islands --check` regénère et compare au CSV (code 1 en cas d'écart). Vérifié aussi avec le
  `functions.csv` exporté après reconstruction : même résultat (le seul usage de `functions.csv`
  est la liste des débuts pour la règle des trous).
- `--islands --data FICHIER` écrit les variables nommées par relocation (§4).
- Les notes ne citent jamais le nom courant de l'export : la sortie ne dépend que des
  bibliothèques, de l'image et des CSV versionnés.

### 1.2 Méthodes, dans l'ordre

1. **Validation** : les 210 correspondances exactes de `sdk-matches.csv` situées dans les îlots sont
   recherchées par la comparaison sémantique. 209 sont retrouvées. `_PP_delay` (8C1FD766, `pc.obj`)
   ne l'est pas : impasse mineure, non élucidée (le code de la bibliothèque s'arrête au premier
   littéral lu, 34 octets sur 38).
2. **Sémantique** ([45] P1.11) : comparaison instruction par instruction à chaque adresse paire des
   îlots. Une seule place, encadrée par les voisins déjà placés du membre. Au moins 6 octets de
   code, 24 sans voisin placé. Une adresse où le même code porte un autre nom est rejetée, sauf
   ordre serré (voisins à moins de 0x40 des deux côtés).
3. **Code identique dans l'ordre** : deux fonctions d'un membre au code identique, deux places
   encadrées : on les place dans l'ordre du membre (`waveMail_euc_first/second_byte`, les talons
   `vsStart/StopPppDaemon`, `vsStart/StopTcpipDaemon`, `waveMail_strchr/strrchr_substring_a`…).
4. **Relocations** : chaque fonction placée (exacte ou non) donne la valeur de ses littéraux
   `R_SH_DIR32`. Un symbole de fonction dont la valeur tombe dans un îlot est nommé. Si le nom nu
   est déjà placé ailleurs (aiguillage `mdm*`), la cible prend le suffixe `_ADDR`.
5. **Cible de branchement** (nouveau) : de même, un `bsr`/`bra` d'une fonction placée vers une
   fonction de son membre nomme la cible.
6. **Ancrage** : une fonction non placée du membre, au même écart qu'une fonction placée, si la
   comparaison sémantique réussit à cet endroit.
7. **Talon** : une fonction de moins de 6 octets (`bra f ; nop`) n'est placée que si son
   branchement atteint la fonction de la bibliothèque déjà placée.
8. **Trou** : entre deux fonctions placées d'un membre, autant de débuts dans l'image que de
   fonctions dans la bibliothèque. Squelette d'opcodes ≥ 0,80 (`speculative` sous 0,85), rapport
   des tailles entre 0,7 et 1,4.

Garde-fou de toutes les méthodes : la **cohérence des branchements**. Une cible externe qui est
une fonction placée du même membre doit être à l'adresse de l'image. Les relocations de section
(symbole sans nom) ne sont pas des cibles : elles sont marquées `.sec`.

Confiance : `certain` exigerait l'octet près, au moins 16 octets de code, une place unique et pas
d'ordre serré. Aucune ligne ne l'atteint : toutes sont `probable`.

### 1.3 Comparaison avec [61]

| | Nombre |
|---|---:|
| Propositions de [61] | 91 |
| … reprises à l'identique par le générateur | 79 |
| … reprises comme lignes à la main (statiques `md5c.c`, alignement) | 10 (dont 3 `speculative`) |
| … corrigée | 1 |
| … écartée | 1 |
| Noms nouveaux | 16 |

- **Correction** : [61] plaçait `waveMail_kanji_first_byte` en 8C238FDA. Dans la bibliothèque, ce
  talon (`bra waveMail_sjis_first_byte`) est suivi de mots de pool (`0080 00A0 00DF …`). Dans
  l'image, ces mots suivent 8C238FDA, d'où l'appariement de [61]. Mais 8C238FDA fait
  `bra 8C238F8E` (`waveMail_sjis_second_byte`) : c'est `waveMail_kanji_second_byte`. Le talon
  `kanji_first_byte` est en 8C238FD6 (`bra 8C238F6C`). Le pool est rangé ailleurs dans le build de
  l'image. Pattern versé dans [45] P1.11.
- **Écartée** : `free` (8C379D2E), cible de relocation hors des îlots, contraire à la décision
  `malloc9`/`free9` (§5).
- **Méthodes non regénérées** : l'alignement global (Needleman-Wunsch, `align.py` de [61]) et
  l'ordre du source RFC 1321 de `md5c.c`. Leurs 10 lignes sont versionnées à la main, avec la
  méthode et le score dans la note : `MD5Transform`, `Encode`, `Decode`, `MD5_memcpy`,
  `MD5_memset`, `DPD_send_pkt` (0,87), `waveMail_isalnum` (0,92), et en `speculative`
  `DPD_reset_interface` (0,80), `waveMail_format_int` (0,82), `waveMail_strcmp_nocase` (0,81).
  `AvepppInitialize2`, `ntInfGetNetworkInfo`, `waveMail_atotime_substring` et les `mdmRx/Tx*`
  d'alignement sont désormais générés (branchement, ancrage, code identique).
- **Nouveaux** : `PP_Com_ioctl` (8C1FE420, appelée par `PP_ComClose`), `PP_ComInitialize`
  (8C1FE4D6, `rts ; mov #0,r0` entre `PP_ComLineSence` et `PP_ComTerminate`), `ntInfInit`
  (8C23EAAA, appelée par `ntInfIsNetworkInfo`), `waveMail_tolower` (8C2388A4), les six
  `waveMail_*_substring(_a)` restants et `waveMail_kanji_first_byte` (8C238FD6).

Décision `mdm*` (annoncée) : les noms nus restent sur l'implémentation A ; l'aiguillage garde
`mdmInit_8C205F4C`, `mdmOpen_8C205F72`, `mdmRead_8C205FA8`, `mdmRxAvailSize_8C205E94`,
`mdmTxFreeSize_8C205F1E`, `mdmGetCommState2_8C2060F6`, `mdmClose_8C20618E`. La règle est générale :
une cible de relocation dont le nom est aussi placé par une autre méthode est suffixée.

Reproduction :

```bash
python3 -I tools/match_sdk_libs.py --islands --data /tmp/variables.csv   # réécrit le bloc sdk-island
python3 -I tools/match_sdk_libs.py --islands --check                     # compare, sans écrire
```

## 2. Débuts de fonction

Règle `island` de `tools/function_bounds.py` : chaque ligne `sdk-island` non `speculative` de
`sdk-analysis-names.csv` absente de l'export devient une ligne `create`/`split`, provenance
`sdk-island`, `probable`, si elle suit une fin de fonction. `--check` vérifie que la ligne est
toujours dans le CSV des noms et qu'elle suit une fin de fonction.

| Adresse | Nom | Origine |
|---|---|---|
| 8C1FDCD2 | `Pd_get_parameter` | [61] |
| 8C2043DE | `AvepppSetDisconnectScript` | [61] |
| 8C20474E | `PP_start_arp_timer` | [61] |
| 8C20475C | `PP_stop_arp_timer` | [61] |
| 8C238FDA | `waveMail_kanji_second_byte` | [61] (nom corrigé) |
| 8C23C912 | `vsStopPppDaemon` | [61] |
| 8C23C922 | `vsStopTcpipDaemon` | [61] |
| 8C1FE4D6 | `PP_ComInitialize` | nouveau |
| 8C238F38, 8C238F5C, 8C238F60, 8C238F64, 8C238F68 | `waveMail_*_substring_a` | nouveaux |
| 8C238FD6 | `waveMail_kanji_first_byte` | nouveau |

Effet de bord : la régénération du CSV a aussi ajouté 8C23FD5C (règle `prologue` existante).
C'est `boot_external_binary`, nom d'`analysis-names.csv` jamais appliqué en phase 13 (« adresse
dans le corps d'une autre fonction ») ; il l'est maintenant. La ligne est gardée.

## 3. Mesure sur la copie Ghidra

Trois passages `-process -noanalysis` sur `build/ghidra-p14-2` : `ApplyBounds post`,
`ApplySdkMatches`, `ApplyFunctionNames` (CSV de `name_functions.py --out` vers le scratchpad),
`ApplyGlobals`, `ExportFunctions`. Aucun fichier de `symbols/` généré par le pipeline n'a été écrit.

| Passage | ApplyBounds | ApplySdkMatches | ApplyFunctionNames | Fonctions exportées |
|---|---|---|---|---:|
| 1 | 14 créées | 39 appliqués, 25 fonctions créées, 9 étiquettes asm, 8 noms ANALYSIS remplacés | 120 appliqués | 20 009 |
| 2 | 1 coupée (8C23FD5C) | 12 noms ANALYSIS remplacés | 1 appliqué | 20 010 |
| 3 | rien | rien | rien | 20 010 (identique) |

Noms des îlots appliqués : **100** sur 106 lignes (103 applicables). Manquent les 3 `speculative`
et les 3 `scif_*` (§6).

Le passage 2 est nécessaire pour 12 lignes exactes nouvelles : leur nom était déjà celui de
l'export, mais en source ANALYSIS (`ADXSTM_Finish`…). `ApplySdkMatches` les compte « déjà nommés »
sans passer la source à IMPORTED. Au passage 1, `name_functions.py` ignore alors la ligne
`sdk-analysis` (adresse exacte) et l'enveloppe (`cvFsFinish_wrap`) l'emporte ; le passage 2 la
corrige. Point fixe en 3 passages, conforme à SC-005.

## 4. Variables

Les 24 variables de [61] sont retrouvées à l'identique par `--islands --data` (cibles de
relocation hors du texte, une seule valeur). Elles entrent dans `symbols/globals.csv` avec la
provenance `sdk-island` (ajoutée à `tools/check_globals.py`) et la valeur de `pso-ram.bin`.

- Types lus sur la largeur des accès : `u32` (compteurs, drapeaux, tailles), `u8` pour
  `mdmDTEModemControlRegister`/`StatusRegister` (accès `mov.b`), `u8 *` pour les tampons et les
  pointeurs de lecture/écriture de `mdmDdal*` (valeurs des dumps : 8C50BBE4 + 0xC80 = 8C50C864,
  pointeurs dans ces tampons).
- `PP_ppp_str` et `store_login_script3` sont des structures ou tampons de taille inconnue : seul le
  premier octet est typé (`u8`), comme le dit la note.
- `PPP_Executing` (`int`) a une lecture `mov.w` en 8C1FF914 : conversion vers un champ `short`.
  `check_globals` l'admet nommément (`NARROW_READS`) ; pattern dans [45] P1.11.
- Écartés comme en [61] : `mdmDTEDEV_SETEVENT(_MASK)` (trois valeurs : accès par octet).

`symbols/types/globals.h` n'a pas changé : les types sont ceux de `base.h`.

## 5. Zone SDK : bibliothèques plus récentes

`tools/match_sdk_libs.py --extra DIR=LABEL` (répétable) apparie R10.1 **avec** les bibliothèques
plus récentes dans une même passe. Un même code sous deux noms dans deux versions est un conflit :
rien n'est écrit. Une ligne n'est gardée que :

- à une adresse que R10.1 ne place pas (les 4 101 lignes de R10.1 sont inchangées : vérifié à
  l'octet sans `--extra`) ;
- sous un nom que R10.1 ne place pas ailleurs ;
- hors de `EXTRA_EXCLUDE` (décisions, ci-dessous).

`sdk_version` vaut `R11b` ou `SL2.00J` ; la note finit par « bibliothèque plus récente ». Le CSV est
figé comme avant (bibliothèques hors dépôt).

```bash
python3 -I tools/match_sdk_libs.py --extra ../misc/katana-sdk-r11b/x/Libraries=R11b \
  --extra ../misc/katana-sdk-2.00j/is3/429c5d0/Group6=SL2.00J --stats
```

| Catégorie (368 lignes : 367 R11b, 1 SL2.00J) | Lignes |
|---|---:|
| confirmations de noms CRC (dont 13 noms C++ à double `_`) | 103 |
| confirmations de noms d'analyse (même nom ; deviennent exacts, IMPORTED) | 226 |
| `FUN_` ou absentes de l'export, dans la liste de [61] | 23 |
| talons de 2 à 6 octets d'une section exacte unique, absents de l'export | 8 |
| corrections d'un nom d'analyse décalé d'une fonction (`mwGsc*` 8C35ABCC..D4) | 3 |
| `gdFsInit` 8C375B00 (6 octets, méthode `anchored`) au lieu de `gdFsInitOvl_wrap` | 1 |
| contradictions de [61] tranchées pour le nom exact | 4 |

Sur les 27 `FUN_` de [61], 23 sont intégrés. Les 4 `kmiMemCopy8/4/2/1` (8C38F3F6..8C38F432) sont
en conflit : R11b `ninja` nomme le même code `njTexMemCopy8/4/2/1`. Rien n'est écrit (décision
« kmiMemCopy en double reste probable » : 8C3C2EA0/8C3C2EBE gardent leurs lignes `probable`, qui
sont elles-mêmes en conflit avec `memcpy8`/`memcpy4` de R11b).

Les talons courts sont pris quand la **section entière** est unique : l'écart dans la section est
alors sûr. [61] les écartait comme ambigus ; l'ambiguïté vraie (`mwPly*` contre `mpa*` de 2.00J,
8C362C38..8C362C50) est détectée comme conflit et n'est pas écrite. Exemple : `ADXT_StartMem`
(8C35DE84, 2 octets, `mov.l #0x40000000,r6`) entre par continuité dans `ADXT_StartMem2`.

### 5.1 Les 10 contradictions, une par une

| Adresse | Nom actuel | Nom exact | Décision | Raison |
|---|---|---|---|---|
| 8C23FDCC | `boot_sg_dpldr` (analyse) | `ntLDBrowser` | **exact** | section `sg_dpldr.obj` de `nt_utl` R11b entière (56 o.) ; le code charge `sg_dpldr.bin`, le nom d'analyse décrivait l'effet |
| 8C363F66 | `mwRnv2LoadTexYuv420` (chaîne) | `mwRnv2LoadTex` | **exact** | section `rnv2tex.obj` unique ; `mwRnv2LoadTexYuv420` est en 8C363EA8 (nom CRC confirmé) ; le message d'erreur cité est celui de la fonction appelée |
| 8C36494C | `cvfs_call_err` (sdk-analysis) | `cvFsError` | **exact** | section `sg_cvfs.obj` ; la ligne descriptive est retirée de `sdk-analysis-names.csv` |
| 8C379C56 | `malloc9` (thunk) | `syMalloc` | écartée | décision : `malloc9`/`free9` gardés |
| 8C379C60 | `malloc9` (thunk) | `malloc` | écartée | idem |
| 8C379C6A | `malloc9` (USER_DEFINED) | `syMalloc_default_malloc` | écartée | idem, nom voulu du projet (`map_object.h`) |
| 8C379D24 | `free9` (thunk) | `syFree` | écartée | idem |
| 8C379D2E | `free9` (thunk) | `free` | écartée | idem |
| 8C379D38 | `free9` (USER_DEFINED) | `syMalloc_default_free` | écartée | idem |
| 8C3E8198 | `__dt__23CommonMemoryInformationFv_wrap` (enveloppe) | `__end_dteapi_cc_f` | **exact** | section `dteapi.obj` de `modem` entière ; c'est le destructeur statique du fichier, qui appelle le destructeur |

Les six écartées sont dans `EXTRA_EXCLUDE` (outil), avec leur nom R11b. Aucune n'est une
contradiction CRC : `symbols/sdk-crc-overrides.txt` est inchangé. Les noms exacts remplacent les
noms d'analyse par `ApplySdkMatches` (ancien nom gardé dans le commentaire).

Lignes retirées de `sdk-analysis-names.csv` (remplacées par une ligne exacte) : `cvfs_call_err`
(8C36494C) et `mwGscInit`/`mwGscInitStatic`/`mwGscFinish` (8C35ABCC..8C35ABD4, décalés d'une
fonction : la section exacte place `mwGscInit` en 8C35ABC8).

## 6. Début de l'îlot `shc_misc`

`symbols/source-layout.csv` : `range:8C23C08C-8C23CA08` (au lieu de 8C23C698). Indices ([45] P1.1) :

- 8C23C08C est `scif_init` (relocation de `dbInit`, exact) ; la plage 8C23C08C..8C23C698 compte
  19 `mov.w @(disp,PC)` et 3 `tst #imm,r0`, absents du code mwshc ;
- 8C23C014..8C23C08C est le literal pool de `TObjDFEnding_render` (mwshc) : adresses 8C34…,
  flottant `0x3DCCCCCD` ;
- le membre `sh4scif_` de R10.1 fait 1 804 octets ; l'image en a 1 548 (autre build), avec les mêmes
  douze fonctions dans le même ordre (§7).

Le nom de fichier `third_party/shc_misc_8C23C698.c` est gardé (identifiant cité ailleurs).
`translation_units.py --stats` passe de 1 282 à 1 281 lignes : l'unité heuristique
`unit_8C23C08C` (7 fonctions, `speculative`) disparaît dans l'îlot. `gen_sources --check` (vers le
scratchpad) place bien `8C23C08C..8C23C620` dans le fichier de l'îlot.

## 7. Impasses et pistes

- **`scif_*` non appliqués** : `scif_init`, `scif_open`, `scif_putq` (8C23C08C, 8C23C114, 8C23C208)
  sont générés, mais `analysis-names.csv` nomme ces adresses `db_serial_*`, et ses noms passent
  avant (`name_functions.py`). Ce fichier n'est pas dans mon chantier : à trancher par l'agent
  principal (retirer les trois lignes, ou garder les noms descriptifs).
- **Piste `sh4scif_`** : l'ordre du membre donne aussi `scif_close`, `scif_TxFreeSize`, `scif_get`,
  `scif_isget`, `scif_isbreak` entre 8C23C16E et 8C23C334, et `isr_frxi`/`isr_ftxi`/`isr_feri`/
  `isr_fbri` = 8C23C334, 8C23C454, 8C23C4E8 (`db_serial_isr_error`), 8C23C620
  (`db_serial_isr_break`). Non proposé : build différent, noms d'analyse déjà posés.
- **Piste `sg_dpldr`** : 8C23FD5C..8C23FE04 (`boot_external_binary` + `ntLDBrowser`) est du SHC
  (`mov.w @(disp,PC)` en 8C23FDB6, section exacte de `nt_utl`), hors des plages d'îlots. Une règle
  `range:` dans `source-layout.csv` est à envisager.
- **`_PP_delay`** non retrouvé par la comparaison sémantique (§1.2) : non élucidé.
- **Statistiques de `name_functions.py`** : la table « par provenance » ne liste pas `sdk-island`
  (les lignes sont comptées dans le total). Fichier hors de mon chantier.
- **Passage supplémentaire** : `ApplySdkMatches.java` ne passe pas en IMPORTED un nom déjà égal
  (§3). Une ligne de code le ferait converger en un passage ; hors de mon chantier.
- Les signatures déduites (`analysis-signatures.csv`, `signatures.csv`) citent encore
  `boot_sg_dpldr`, `cvfs_call_err`, `mwGscInit` : elles sont regénérées par le pipeline
  (fusion par adresse).

## 8. Auto-contrôle (20 tirages, graine 2026)

`random.Random(2026).sample(...)` sur les 145 éléments probables produits ici (106 lignes de noms
d'îlots, 24 variables, 15 bornes). Script : scratchpad de la session (`us2/selfcheck.py`). Chaque
nom est recomparé à la bibliothèque ; chaque variable ou relocation est recherchée comme littéral
dans les fonctions citées ; chaque borne est relue (fin de fonction avant).

| Adresse | Élément | Méthode | Contrôle |
|---|---|---|---|
| 8C1FCA84 | `MD5Transform` | ordre du source | dans la section exacte `MD5Final` 8C1FCA1C (3 034 o.) |
| 8C1FD57C | `Decode` | ordre du source | idem |
| 8C1FE4D6 | borne `create` | island | précédée de `rts ; mov.l @r15+,r14` |
| 8C1FF362 | `ppp_is_abort` | sémantique | instruction près |
| 8C2043D8 | `AvepppTerminate` | sémantique (ordre serré) | instruction près |
| 8C2043DE | `AvepppSetDisconnectScript` | sémantique | instruction près |
| 8C2045D8 | `PP_start_timer` | sémantique | instruction près ; cibles 8C20461C, 8C204764 (`PP_GetTimeLow`) |
| 8C204660 | `PP_timerproc` | branchement | `bsr` depuis `PP_TimerTask` en 8C204716 (et relocations de [61]) |
| 8C238842 | `waveMail_iswhite` | sémantique | octet près |
| 8C238938 | `waveMail_isxdigit` | sémantique | instruction près ; cible 8C2388A4 (`waveMail_tolower`) |
| 8C238F68 | `waveMail_atotime_substring_a` | ancrage | `bra 8C238CDE` = `waveMail_atotime_substring` |
| 8C238FD6 | borne `create` | island | précédée de `rts ; mov #0,r0` |
| 8C2397FC | `waveMail_strcmp_nocase` | alignement | squelette 0,77 : **faible** (déjà `speculative`) |
| 8C239874 | `waveMail_safe_mod` | sémantique | instruction près |
| 8C23C912 | borne `create` | island | précédée de `rts` |
| 8C337EAC | `PP_TaskTerminateReq` | relocation | littéral dans `PP_TimerTask` |
| 8C50B088 | `PP_ppp_str` | relocation | littéral dans 6 fonctions citées sur 6 |
| 8C515264 | `PP_MdmExtRxBufPtr` | relocation | littéral dans `PP_ComOpen` |
| 8C515384 | `mdmDdalRxBufferSize` | relocation | littéral dans `mdmInit`, `mdmOpen`, `mdmRxAvailSize` |
| 8C515390 | `mdmDdalRxBufferWritePtr` | relocation | littéral dans `mdmOpen` |

Verdict : **19/20 solides**, 1 faible (`waveMail_strcmp_nocase`, déjà `speculative`, jamais
appliqué ; [61] mesurait 0,81 avec la taille de l'export, ici 0,77 avec celle de la
bibliothèque). Les 368 lignes exactes de la zone SDK ne sont pas tirées : elles sont exactes par
construction (octets non masqués égaux), et leur CSV se regénère à l'identique.

## 9. Fichiers modifiés

- `tools/match_sdk_libs.py` : `--islands` (générateur des îlots), `--extra` (bibliothèques plus
  récentes, `EXTRA_EXCLUDE`) ; cœur exact factorisé en `match()`, sortie R10.1 identique.
- `symbols/sdk-analysis-names.csv` : +96 lignes `sdk-island`, +10 à la main, −4.
- `symbols/sdk-matches.csv` : +368 lignes (`--extra`).
- `tools/function_bounds.py` : règle `island` ; `symbols/function-bounds.csv` : +15 lignes.
- `symbols/globals.csv` : +24 ; `tools/check_globals.py` : provenance `sdk-island`, `NARROW_READS`.
- `symbols/source-layout.csv` : début de `shc_misc` à 8C23C08C.
- `docs/45-codegen-patterns.md` : P1.11 complété, une ligne d'index.
