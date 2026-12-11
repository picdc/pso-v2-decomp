# 238 — Phase 134, lot 4 : `sdk_text`, pool de fin de membre et restes (US4)

_Worktree `wt/p134-4`, branche `phase134-4`. 2026-12-11. Brouillon durable :
`../scratch/p134/lot4/` (rapports `report-avant.csv` et
`report-apres.csv`, scripts `bin/`, copies d'origine `sdk_equiv.orig.py`, `sdk.orig/`,
`globals.orig.csv`, auto-contrôle `selfcheck.txt`, recherche par contenu `bycontent.txt`)._

## Bilan

| Mesure | Début du lot (docs/237 lot 3) | Après |
|---|---:|---:|
| `sdk_matched` | 4 752/4 912 | **inchangé** (définition non touchée) |
| `sdk_equiv` | 75 (5 456 octets, 0,85 %) | **79** (5 726 octets, **0,89 %**) |
| Restes hors des deux indicateurs | 85 | **81** |
| Contre-épreuves réelles refusées | 6/6 | **7/7** (+ `syG2Write`) |
| Mutations synthétiques refusées | 6/6 | **10/10** (+4) |
| `sdk_equiv.py --check` | OK | **OK** (deux `--write` identiques) |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `check_proofs_symbols.py --check` | 0 | **0 contradiction** |
| Auto-contrôle (graine 2026) | — | **20/20**, et 79/79 en relecture complète |

Entrées nouvelles : `mwPlySetAudioSw` 8C34FCA4, `gdFsReadWG` 8C375740, `syExtChkDisableSyncDev`
8C3872BE, `ETD_PciInit` 8C3DD0B4. Toutes viennent de la règle du pool de fin de membre (§ 1).

`_syRtcDbgWriteLog` **reste**. Elle est acceptée pour une raison explicite : ses mots +0x20 à +0x2C
sont lus par des littéraux que l'image prend ailleurs, et ces littéraux sont vérifiés par nom (§ 1.3).

Aucune recompilation, aucune variante, aucun `permute.py`. Aucun pattern pour docs/45.
`symbols/globals.csv` et `symbols/types/globals.h` ne changent pas (§ 3).

## 1. Pool de fin de membre

### 1.1 Le problème

Un membre SYSROF ou ELF court de son symbole au symbole suivant. Après le code, il garde souvent le
pool partagé du module, lu par les voisines. L'image a une autre disposition à cet endroit. Avant ce
lot, les mots du membre après le code étaient comparés à leur place, sauf les relocations masquées.
Deux effets contraires en sortaient :

- `mwPlySetAudioSw` était refusée à code égal. Ses mots +0x10 à +0x1A forment le pool des voisines,
  et deux d'entre eux sont relogés vers des externes, absents à cette place dans l'image.
- `_syRtcDbgWriteLog` était acceptée. Ses mots +0x20 à +0x2C sont des relocations vers une section
  de données, donc masquées, alors que l'image y a d'autres octets.

### 1.2 La règle

Elle est appliquée dans `compare()` (fonctions `code_words`, `tail_pool`, `masked_reloc`).

1. **Fin du code.** On parcourt le code du membre depuis son début : suite des instructions, cibles
   des `bt`/`bf`, `bra` (arrêt après la case de délai), `rts`/`rte`/`jmp @Rn` (arrêt après la case de
   délai). Les appels (`bsr`, `jsr`, `bsrf`) continuent. La fin du code E est le mot qui suit la
   dernière instruction atteinte. Avant E, rien ne change.
2. **Après E**, un mot n'est comparé à sa place que si une instruction atteinte le lit, et si
   l'instruction de l'image au même décalage lit la même place.
3. Si l'image prend ce littéral ailleurs, le mot est vérifié par la règle des littéraux : même
   constante, ou adresse du même nom. Cela vaut même quand les deux mots d'instruction sont égaux.
4. Un mot qu'aucune instruction atteinte ne lit n'est pas comparé. C'est le pool des voisines, ou du
   code non atteint. Si l'un de ces mots diffère de l'image ou est relogé, la plage est listée :
   `//   +OFF nonlu [0xE:0xS] ADRESSE`.
5. **La règle ne s'applique pas** quand on ne connaît pas l'étendue de ce que le code lit ou
   exécute. Quatre cas : un `braf` (table de saut) ; un `mova` qui n'est pas suivi d'un
   `fmov.s @r0,FRn` (table lue par r0) ; un mot atteint qui est aussi lu comme donnée ; un
   branchement hors de [début, fin) vers un décalage qui n'est pas un symbole. Ce dernier cas
   couvre les tranches : le code peut continuer après la coupe et revenir. Exemple :
   `mwSfdExecTexSvrHndl` saute vers son épilogue, placé après la coupe.
6. **Tout mot lu est vérifié.** Prenons une instruction atteinte qui lit un mot relogé, masqué à sa
   place jusqu'ici : externe inconnu par nom, ou pointeur vers une section de données. Elle passe
   désormais par la règle des littéraux. Le mot doit donc valoir son nom, ou sa base `@base`.
   Exception : les ancres de `section_bases`. Leurs mots de données sont justement les votes.
7. **Même mot, autre place.** Si un `mov.l` est égal dans les deux codes mais que sa cible n'est pas
   à la même place (fonction alignée autrement), il passe lui aussi par la règle des littéraux.
   Cela concerne un mot (`+006C lit _mwRnv2Destroy` dans `equiv_katana_sofdec.equiv`) et les
   `=const` +6 et +A de `syExtChkDisableSyncDev`.

Pourquoi c'est sûr : la fonction n'exécute que les instructions atteintes, et elle ne lit que les
mots que ces instructions désignent. Les premières sont comparées comme avant. Les seconds sont tous
vérifiés, à leur place ou par valeur. Ce qui reste n'influe pas sur le comportement de la fonction.

Effet de bord : 4 `@sym` disparaissent des `.equiv`. Ce sont `_syChainAddHandler`,
`_syChainDeleteHandler`, `_mwRnv2SetDispSw` et `_SFD_TermSupply`. Il s'agissait de relocations
égales dans des queues de membre que la fonction ne lit pas. Ces vérifications ne prouvaient rien sur
la fonction. En sens inverse, la règle 6 ajoute 27 lignes `lit` aux fonctions déjà acceptées : des littéraux de données nommées,
lus en place, et désormais vérifiés par nom (`_tcp_maxidle`, `_mw_start_time`,
`_mwg_sfd_build+0x…`, `_sygRtcStat`…).

### 1.3 Résultat

| Fonction | Plage non lue | Raison de l'entrée ou du maintien |
|---|---|---|
| `mwPlySetAudioSw` 8C34FCA4 | [0x10:0x1A] | code [0:0x10) égal (`jmp @r3` en +C) ; seul mot lu : `_SFD_SetCond`, pris en +0x28 dans l'image (vérifié par nom) |
| `gdFsReadWG` 8C375740 | [0x3E:0x78] (tranche) | code [0:0x3E) égal ; 3 littéraux pris ailleurs (`@base:DSG+0x0`, `_gdFsReopenHn`, `_gdFsRead`) ; ensuite, une statique du membre |
| `syExtChkDisableSyncDev` 8C3872BE | [0x60:0x6E] (tranche) | code [0:0x60) égal ; 2 constantes et `_syG2Write` lues ailleurs (autre alignement) |
| `ETD_PciInit` 8C3DD0B4 | [0x60:0xB8] | code [0:0x60) égal (10 `bsr`/`bra` par nom) ; après, du code que la fonction n'atteint pas (les anciens « `bra` hors fonction » étaient là) |
| `_syRtcDbgWriteLog` 8C37A880 (déjà acceptée) | [0x20:0x2C] | **reste** : les 3 mots sont lus par des littéraux que l'image prend en +0x2C et plus loin, vérifiés par nom (`_sygRtcStat`, `_sygRtcDbgLogMax`, `_sygRtcDbgLogAddr`) |
| `syRtcGetDate`, `mwSfdStartSj`, `mwSfdExecDecSvrHndl`, `mwPlySetCompoMode` (déjà acceptées) | listées | relocations masquées, non lues, dans la queue du membre : maintenant écartées explicitement |

Aucune fonction acceptée ne sort. Comptes : 75 → 79.

### 1.4 Contre-épreuves

Réelle (`equiv_contre.equiv`) :

| Fonction | Écart |
|---|---|
| `syG2Write` 8C37B2C4 | le mot de pool +0x20A, après la fin du code (+0x204), est lu en place et diffère : il reste comparé. Autres écarts : pools lus +0xBA et +0x172 |

Les refus réels de `mwPlyInitSfdFx` (+D8) et de `syG2Read` (+DE, +E2) sont des pools lus avant la
fin du code : ils tiennent aussi.

Synthétiques (`--check`) :

| Mutation | Résultat | Sans les règles de lecture |
|---|---|---|
| 7. littéral pris ailleurs par une fonction à mots non lus, +4 (`mwPlySetAudioSw` +4) | refusée | — (fonction refusée avant) |
| 8. dernier mot du code avant la plage non lue (`mwSfdStartSj` +18) | refusée | refusée |
| 9. littéral de donnée nommée lu en place, +4 (`mwSfdStartFname` +38) | refusée | **acceptée** (masqué) |
| 10. mot relogé de la CSG de `tcp_disp` +0x28 (§ 2) | refusée | **acceptée** (masqué) |

## 2. `AT_apiCall` : les 56 relocations de la CSG vérifiées par nom

Avant ce lot, la règle `@base` admettait le décalage +0x24 de `AT_apiCall`, hors des décalages votés
(0 et 0x10), parce que la CSG de `tcp_disp` (0x104 octets) avait le même contenu que l'image. Ses
56 relocations étaient masquées.

Désormais, `section_reloc` vérifie chaque mot relogé d'une section admise par son contenu. Le mot de
l'image à base + décalage doit valoir l'adresse de sa cible, cherchée par nom : externe
(`functions.csv`, sinon `globals.csv`), fonction d'une section de code du module (`functions.csv`),
ou symbole nommé d'une section de données (`globals.csv`). Un mot qu'on ne peut pas vérifier rend la
section « non égale ».

`tcp_disp` (R10.1 `tcp.lib`), base 8C405658 : **56/56 vérifiées**. Ce sont des pointeurs vers
33 fonctions du module, de +0x24 à +0x100 : `DSP_API_ErrorProcess` 24 fois, puis `DSP_CallGetConfig`,
`DSP_CallTCP_Open` à `DSP_CallTCP_Receivef`, `DSP_CallUDP_*`, `DSP_CallIP_*`, `DSP_CallRoute*`,
`DSP_CallArp*`… Chaque adresse est celle de la fonction de même nom dans `functions.csv`.
`AT_apiCall` reste acceptée. La mutation 10 prouve que la vérification porte. Le détail est rejouable
avec `bin/csg.py`.

## 3. Symboles BSG de `tcp_disp` (`_tcb`, `_ucb`, `_icb`, `_mcb`) : non nommés

J'ai recensé toutes les relocations vers ces symboles, dans tous les kits (`bin/bsg.py`). Il n'y en a
que dans trois fonctions :

| Membre | Fonction de l'image | Verdict |
|---|---|---|
| `_TcpRcvProc` (R10.1 SYSROF et ELF) | aucune : pas de nom dans `functions.csv`, et aucune fonction de 8C3D5000 à 8C3E0000 ne lui ressemble (meilleure : 3 écarts sur 4 octets) | rien à lire |
| `_INI_AllocateBuffer` (R10.1) | 8C3D74CC, refusée | `mov #0x23` contre `mov #0x0A` en +2A (tailles de tables différentes) ; et `_streambuf_area` décalé |
| `_TcpIntervalTimerTaskFunc` (R10.1, NETSDK104) | 8C3D7504, refusée | registres, `mov.w`, externes différents |

Aucun membre identique ne les lit. La règle demandée (« seulement si une relocation d'un membre
identique le prouve ») ne permet donc pas de les nommer. Les bases déduites de `INI_AllocateBuffer`
(8C5BAA38 pour les quatre) passent par une fonction d'une autre version : laissées, comme en docs/237.

## 4. Les restes : 81 fonctions hors `sdk_matched` et `sdk_equiv`

Il y en avait 85. 4 entrent (§ 1). Classement relu avec `bin/dump.py` (mots comparés), `bin/dld.py`,
`bin/statics.py` et `bin/bycontent.py`. Les décodages restent dans le brouillon.

### 4.1 Aucun membre de ce nom (38)

Deux recherches ne trouvent rien. La première compare chaque fonction aux membres de tous les noms,
sur les 8 premiers octets puis avec `compare`. La seconde la cherche à tout décalage de toute section
de code (statique sans symbole), sur 12 octets puis avec `compare`. Aucun résultat n'a moins de
3 écarts, hors coïncidences de prologue refusées pour « taille ».

| Cause | Nombre | Fonctions |
|---|---:|---|
| Pilote LAN `dl_*`, autre version de `Dld_main` (dclan) | 30 | `dl_detect_gaps_bridge` à `dl_reset_card` (8C3DBA34 à 8C3DD4A0). 7 ont un `DLD_*` de même suffixe, tous différents. Le plus proche, `DLD_release_type`, ne diffère que par 2 littéraux (externes `_DLDBSS_*` inconnus) : nom différent, aucune preuve possible ici. Les autres ont de 7 à 119 écarts |
| Fonctions du jeu ou statiques sans membre | 8 | `mwsfdsub_set_default_cond`, `mwMngPreInit_wrap` (6 octets), `gdfs_is_iso9660_pvd`, `gdfs_mount_disc` (statique R11b à code différent, voir `gdFsInitG`), `syextchk_get_device_stat`, `FUN_8c3d5bb4` (`pd_ftp` d'une autre version, docs/237), `mainana_launch`, `FUN_8c3fff84` |

### 4.2 Membre de même nom, refusé (43)

| Cause | Nombre | Fonctions |
|---|---:|---|
| Autre version : registres ou pile | 3 | `mwlSfdSleepDecSvr`, `syG2DmaOpen`, `syRtcAicaGetCount` |
| Autre version : constantes (`mov #imm`, `mov.w`, pool lu) | 6 | `syG2DmaSetPrm`, `AT_init`, `mwPlyInitSfdFx`, `syG2Read`, `syG2Write`, `INI_AllocateBuffer` |
| Autre version : code inséré, retiré ou déplacé | 9 | `mw_sfd_start_ex`, `mwSfdExecTexSvrHndl` (épilogue ailleurs : 2 `bra` seulement, mais hors de la tranche), `mwSfdPause`, `mwPlySfdInit`, `mwPlySfdCreate`, `mwPlyFinishSfdFx`, `gdFsGetStatG`, `syRtcMakeAgeOfMoon`, `TCP_Rawsend` |
| Autre version : réécrite dès le prologue | 4 | `mwPlyCreateSofdec`, `mwSfdExecDecServer`, `mwPlyExecTexSvr`, `AT_disp` |
| Autre version : plusieurs causes | 1 | `TcpIntervalTimerTaskFunc` |
| Disposition de `_pd_disp` (champ `init` de plus) | 5 | `pd_ftp_init`, `pd_ftp_open`, `pd_ftp_send`, `pd_ftp_close`, `pd_ftp_getaddr` |
| R11b `libNexGen`, autre version (code dès +0 ou +4) | 4 | `ETD_DriverInit`, `ETD_G2Write8`, `ETD_G2Write16`, `ETD_G2Write32` |
| Taille : l'image est plus longue que le membre (autre version) | 6 | `syRtcGetCountForce` (0x8C contre 0x6C), `syExtChkInit`, `syExtChkExit`, `ETD_MadisonInit`, `ETD_CardInit`, `ETD_IsCardEnable` |
| Taille : `functions.csv` recouvre le début suivant | 1 | `njTexMemCopy` 8C38F3A0 (26 octets, alors que `njTexMemCopy32`, prouvé, commence en +0xA) |
| Appel de statique refusé (contre-épreuves) | 2 | `gdFsInitG`, `gdFsReinitG` |
| Courtes (< 8 octets), ancrage contraire | 2 | `mwPlyGetBright`, `mwPlyGetBrightOfst` |

Total : 38 + 43 = 81.

Règles examinées puis écartées :

- **Ancrage à gauche seul** pour `mwPlyGetBright` et `mwPlyGetBrightOfst`. `mwPlySetBrightOfst`
  (acceptée) les place exactement, et leurs 6 octets sont égaux. Mais à droite, `mwPlySetDispZ` les
  contredit : `mwPlyGetDispZ` fait 0x18 octets dans le membre et 6 dans l'image. La règle d'ancrage
  de docs/231 exige qu'aucun côté ne contredise. Je ne l'affaiblis pas.
- **Branchement vers symbole + décalage** (`njTexMemCopy` : `bf` vers `njTexMemCopy32`+0x2A,
  fonction prouvée). La règle serait sûre, mais elle ne servirait qu'à une fonction, et cette
  fonction bute d'abord sur sa taille dans `functions.csv`. Non faite.
- **Même code à la disposition près** (`pd_ftp`) et **registres seulement** : du vrai code
  différent. Non faites, comme en docs/237.

## 5. Points à trancher

1. **`njTexMemCopy` 8C38F3A0** : sa taille de 26 octets dans `functions.csv` (`IMPORTED`) recouvre
   `njTexMemCopy32` (8C38F3AA). Le membre fait 10 octets et tombe dans `njTexMemCopy32`. Avec une
   taille de 10, il ne resterait qu'un `bf` vers `njTexMemCopy32`+0x2A, qu'une règle « symbole +
   décalage d'une fonction prouvée » accepterait. `symbols/` hors de mon lot.
2. **Débuts absents de `functions.csv`** : 8C37577E, statique du membre `gdfs_` (R10.1) en
   `_gdFsReadWG`+0x3E. Son adresse est un littéral en 8C3758EC (pointeur de rappel, dans
   `gdfs_mount_disc`). La zone 8C3DD114 à 8C3DD16C (0x58 octets, après `ETD_PciInit`) est du code
   sans début, que rien n'appelle par `bsr`/`bra`. À signaler à l'agent principal.
3. **`dl_release_type` ≈ `DLD_release_type`** : il n'y a que deux littéraux `_DLDBSS_*` d'écart. Il
   faudrait à la fois renommer la fonction et nommer deux données sans membre identique : pas de
   preuve.
4. **Intégration** : `sdk_equiv.py --check` n'est toujours pas dans `tools/rebuild.sh` (point ouvert
   depuis docs/236). Un renommage de `globals.csv` change les `.equiv` : relancer `--write`.
5. `README.md` : la ligne d'état doit passer à `sdk_equiv` 79/4 912, 0,89 % des octets (pas mon
   fichier).

## Auto-contrôle (graine 2026)

`bin/selfcheck.py` (repris de la phase 133, étendu) tire 20 `@equiv` au hasard et les relit sans
`sdk_equiv.py`. Le membre est relu par `sysrof.functions` ou `mw_compare.parse_object`. Les mots
différents (hors relocations) doivent être listés. Les mots listés égaux doivent relever d'une règle :
`@base`, `@static`, littéral vérifié par valeur ou `nonlu`. Pour `bsr`/`bra`, la cible décodée doit
valoir l'adresse listée, au nom de `functions.csv`. Pour `lit`, la valeur lue doit valoir l'adresse
listée. Pour `@base`, il faut une seule base par module et par section.

Contrôle nouveau pour `nonlu` : la plage commence au décalage listé. Aucune instruction de l'image
avant E ne lit un mot différent de la plage, hors littéraux listés. Le balayage est linéaire et prend
tous les mots.

Résultat **20/20** (dont `gdFsReadWG`, `ETD_PciInit`, `mwPlySetCompoMode`, `gdFsOpenG`,
`tcp_update_rto`), puis **79/79** sur toutes. Au premier passage, deux faux « NON » venaient du
contrôleur, qui ignorait les littéraux pris ailleurs et les `=const` listés à cause de l'alignement.
Je l'ai corrigé.

## Écarts aux règles

- Aucune variante, aucun `permute.py`. Les balayages de script restent sous 300 fonctions par
  passage. Seule la recherche par contenu (`bycontent.py`, `statics.py`) parcourt tous les membres :
  38 fonctions × membres préfiltrés. Aucun processus tué.
- `coverage.py --no-append` seulement (`sdk_equiv 79/4912`, `sdk_equiv_bytes_pct 0.89`).
- Aucun désassemblage ni octet de bibliothèque dans le dépôt : décodages dans le brouillon.

## Fichiers modifiés

- `tools/sdk_equiv.py` : `code_words`, `tail_pool`, `masked_reloc`, `section_reloc` ; options de
  `compare(..., pool=True)` ; mutations 7 à 10 ; docstring et en-tête des `.equiv`.
- `tests/mwshc/sdk/equiv_*.equiv` : 7 fichiers régénérés ; `equiv_contre.equiv` : `syG2Write`.
- Ce document.
- Pas touché : `symbols/globals.csv`, `symbols/types/globals.h` (aucun nom prouvé), `tools/coverage.py`,
  `tools/rebuild.sh`, docs/45, `README.md`.
