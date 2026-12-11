# 237 — Phase 133, lot 3 : noms de bibliothèque et règles de section pour `sdk_equiv` (US3)

_Worktree `wt/p133-3`, branche `phase133-3`. 2026-12-11. Brouillon durable :
`../scratch/p133/lot3/` (rapports `report-avant.csv` et
`report-apres.csv`, classement `classes26.txt`, scripts `bin/`, copie de `globals.csv` d'origine)._

## Bilan

| Mesure | Fin de phase 132 (docs/236) | Début du lot (renommages du lot 4 de 132 déjà intégrés) | Après |
|---|---:|---:|---:|
| `sdk_matched` | 4 752/4 912 | 4 752/4 912 | **inchangé** (définition non touchée) |
| `sdk_equiv` | 59 | 66 (4 286 octets, 0,66 %) | **75** (5 456 octets, **0,85 %**) |
| Contre-épreuves réelles refusées | 5/5 | 4/4 | **6/6** (+2 pour la règle `@static`) |
| Mutations synthétiques refusées | 3/3 | 3/3 | **6/6** (+3 pour `@base` et `@static`) |
| `sdk_equiv.py --check` | OK | OK | **OK** (sortie déterministe : deux `--write` identiques) |
| `check_globals.py` | OK | OK | **OK** (0 erreur) |
| `check_proofs_symbols.py --check` | 0 | 0 | **0 contradiction** |
| Auto-contrôle (graine 2026) | — | — | **20/20**, et 75/75 en relecture complète |

Les 9 entrées nouvelles : `gdFsSetGlobalErrG`, `gdFsOpenG`, `gdFsOpenRangeG`, `gdFsExecServerG`,
`AT_apiCall` (règle `@base`) ; `gdFsLoadDirG`, `TCP_TimerExpire` (règle `@static`) ; les deux statiques
appelées, `gdfs_dirrec_set_current` 8C3757B8 et `tcp_update_rto` 8C3D6A66. `TCP_TimerExpire` et
`tcp_update_rto` entrent aussi grâce au renommage `tcp_rto_table` → `tcp_backoff`.

Aucune recompilation, aucune variante, aucun `permute.py`. Aucun pattern pour docs/45.

## 1. Les 8 fonctions bloquées par un nom de donnée

Les renommages demandés étaient déjà faits par le lot 4 de la phase 132 (docs/236-near-13-lot4.md,
B.4) et sont dans cette branche. Je les ai revérifiés, sans les refaire.

| Adresse | Ancien nom | Nom de bibliothèque | Preuve (relocation du membre sur la même adresse) |
|---|---|---|---|
| 8C5386D8 | `mwply_sfd_err_count` | `mwg_sfd_errcnt` | `mwPlySfdErrFunc` +4 (`@equiv`, `lit _mwg_sfd_errcnt 8C5386D8`) ; `mwPlySfdCreateSj` +0 lit `_mwg_sfd_errcnt+0x4` |
| 8C538698 | `mwply_sfd_err_codes` | `mwg_sfd_errcode` | `mwPlySfdErrFunc` +8 |
| 8C538694 | `mwply_sfd_sj_buffer` | `mwg_sfd_sjadr` | `mwPlySfdCreateSj` +4 |
| 8C40B6F8 | `mwply_sfd_fx_init_count` | `mwg_sfd_init_cnt` | `mwPlyResetSfdFx` +0 |
| 8C5BA3E8 | `pd_recv_buffer` | `pf_ifnum` | `pd_receiver_2nd` +4 (NETSDK104) |
| 8C5BA3EC | `pd_address_len` | `pf_mac_len` | base B 8C5BA3D8 ; `pd_ftp_getaddr` +4 (même code, disposition `_pd_disp` à part) |
| 8C5BA3F0 | `pd_ftp_handle1` | `pf_hndl_arp` | idem, `pd_ftp_open` +26, `pd_ftp_close` +E, `pd_ftp_getaddr` +12 |
| 8C5BA3F4 | `pd_ftp_handle2` | `pf_hndl_ip` | idem, `pd_ftp_open` +4C, `pd_ftp_close` +4 |
| 8C5CF970 | `tcp_packet_queue` | `tcp_que_tbl` | `pd_receiver_1st` +6 et +22 (NETSDK104) |

Résultat : 5 des 8 entrent (`mwPlySfdErrFunc`, `mwPlySfdCreateSj`, `mwPlyResetSfdFx`,
`pd_receiver_1st`, `pd_receiver_2nd`). Les 3 autres (`pd_ftp_send`, `pd_ftp_close`, `pd_ftp_getaddr`)
butent sur la disposition de `_pd_disp` (§ 2) : refus justes.

Anciens noms : `grep -w` sur `tests/`, `symbols/`, `tools/` (et les worktrees `p133-1`, `p133-2`,
`p133-4`, en lecture) : seules les mentions « ancien nom » des notes restent. Une note périmée
corrigée (8C538698 : « tant que `mwg_sfd_errcnt` < 0xF »). Aucune preuve des lots 1, 2 ou 4 n'emploie
un ancien nom. `build/decomp/8C3Dxxxx.c` porte encore `pd_driver_funcs` et `tcp_rto_table` : la
prochaine passe le réécrit.

### Renommages et lignes de ce lot (`globals.csv`, `sdk-reloc`, `certain`)

| Adresse | Avant | Après | Preuve |
|---|---|---|---|
| 8C5BA3F8 | `pd_driver_funcs` `void *[11]` (`analysis`) | **`pd_disp`** `PdDisp` | `_pd_disp` BSG+0x20 de `pd_ftp` (R10.1 `tcp.lib`) ; base B 8C5BA3D8 ; `_pd_disp+0` relogé par `pd_ftp_init` +8 et `pd_ftp_open` +A, lu 8C5BA3F8 |
| 8C410D74 | `tcp_rto_table` `s32[13]` (`analysis`) | **`tcp_backoff`** | `_tcp_backoff` DSG+0x1C de `tcp` (R10.1 ; même décalage D+0x1C dans NETSDK104) ; base DSG 8C410D58 ; contenu de la DSG (0x50 octets) égal à l'image ; étendue 0x34 = 13 mots |
| 8C5BA3D8 | — | **`pf_inf`** `u8[16]` (ajout) | `_pf_inf` B+0 de `pd_ftp` (R10.1 et NETSDK104) ; relogé par `pd_ftp_open` +4, lu 8C5BA3D8 ; passé à `driver_info` par `pd_ftp_init` |
| 8C410D60 | — | **`tcb_struct_size`** `u32` (ajout) | `_tcb_struct_size` DSG+0x8 ; valeur 0x174 égale ; aucune référence |
| 8C410D68 | — | **`tcp_outflags`** `u8[12]` (ajout) | `_tcp_outflags` DSG+0x10 ; référencé par le pool de `TCP_Rawsend` |
| 8C410D58, 5C, 5E, 64 | `tcpnodelack`, `tcp_keepidle`, `tcp_keepintvl`, `tcprexmtthresh` (`probable`) | même nom, **`certain`** | même base DSG et même contenu |

Base DSG de `tcp` : mots de pool relogés DSG+4 et DSG+6 dans l'étendue du membre `_TCP_GetErrcode`
(identique à l'octet en 8C3D6DEA), lus 8C410D5C et 8C410D5E ; et les 0x50 octets de la DSG de R10.1
sont ceux de l'image. Lignes rejouables : `bin/apply_rows.py` sur `globals.orig.csv`.

## 2. `_pd_disp` : disposition réelle

Relevé (`scratch/p132/lot4/bin/litmap.py`, `pd_ftp` de R10.1 contre l'image ; mots décodés dans le
brouillon seulement) :

- R10.1 : `pd_ftp_init` remplit `_pd_disp` avec les externes `DLD_*` (AT_CardType 2 : +0 à +0x14) ou
  `DPD_*` (AT_CardType 1 : +0 à +0x24) : `driver_info`, `access_type`, `release_type`, `send_pkt`,
  `terminate`, `get_address`, puis `reset_interface`, `as_send_pkt`, `set_rcv_mode`, `get_rcv_mode`.
  `_pd_disp` fait 0x34 octets (13 mots, 10 écrits). NETSDK104 n'a pas `_pd_disp`.
- Image : `pd_ftp_init` écrit +0 = `dl_init` (ou 0 pour le modem), puis les dix mêmes fonctions de +4
  à +0x28. Elle appelle `[+0]` s'il n'est pas nul, puis `[+4]` (`driver_info`).
- Les autres fonctions lisent tout décalé de 4 : `pd_ftp_close` `_pd_disp+8` en +0xC,
  `pd_ftp_send` `_pd_disp+0xC` en +0x10, `pd_ftp_getaddr` `_pd_disp+0x14` en +0x18, `pd_ftp_open`
  `mov.l @(4,r13)` → `@(8,r13)` (et `@(8)` → `@(0xC)`).

Conclusion : le `pd_ftp` lié est une autre version, avec un champ `init` de plus en tête. Type
`PdDisp` (11 pointeurs, 0x2C octets) ajouté à `symbols/types/globals.h` ; le commentaire dit les
3 mots de réserve de R10.1 et la borne (`pktdrv_send_buffer` 8C5BA430 = B+0x58, cohérent avec 14 mots,
mais l'alignement suffit aussi à l'expliquer : taille gardée à 0x2C).

Les cinq fonctions `pd_ftp_*` restent refusées : leurs écarts sont du vrai code (déplacement ou
littéral `+4`). Aucune règle « par disposition » n'est ajoutée.

`FUN_8c3d5bb4` (16 octets, après `pd_receiver_2nd`) lit `pd_disp+0x14` (`terminate`) : fonction de ce
`pd_ftp` absente des deux kits. Non nommée.

## 3. Règles de section dans `tools/sdk_equiv.py`

Deux règles, pour ce qui n'a pas de nom. Elles ne s'appliquent qu'après les règles par nom ; sans
elles, le résultat est celui de la phase 132 (66).

### 3.1 `@base` : littéral vers une donnée sans symbole

- **Ancres** : les autres fonctions du même module de la même bibliothèque, placées à l'adresse de
  leur nom (`functions.csv`, une seule adresse) et acceptées par la règle sans les règles de section
  (identiques à l'octet ou égales aux mots vérifiés par nom près).
- **Votes** : chaque mot de pool d'une ancre relogé vers une section de données (t, off) et lu par
  un `mov.l @(disp,PC)` de l'ancre, identique dans l'image, vote pour base = mot de l'image − off.
- **Base** retenue si au moins 2 votes et tous d'accord.
- **Décalage admis** : entre le plus petit et le plus grand décalage voté, ou bien toute la section
  (initialisée : ni B/BSG ni NOBITS) égale à l'image à la base, relocations exceptées.
- Le mot est listé dans le `.equiv` même s'il est égal : `//   +OFF lit @base:SECTION+0xOFF ADRESSE`.

Bases obtenues : `gdfs_` DSG 8C40C8D0 (R10.1 SYSROF et R11b ELF, décalage 0 voté) ; `tcp_disp` CSG
8C405658 (votes 0 et 0x10 ; `AT_apiCall` lit CSG+0x24 : admis par le contenu, 0x104 octets égaux,
56 relocations masquées). `tcp` n'a aucune base par votes (les mots DSG de `_TCP_GetErrcode` sont lus
par d'autres fonctions) : `tcp_update_rto` passe par le nom `_tcp_backoff`.

Restriction des votes, ajoutée en cours de route : sans elle, `_syRtcDbgWriteLog` (acceptée depuis la
phase 132) votait pour des mots de pool de son membre (+0x20 à +0x2C) que la fonction de l'image ne lit
pas ; l'image y a d'autres octets (00015180…). L'unanimité les rejetait déjà ; la restriction les
écarte à la source.

### 3.2 `@static` : appel d'une statique sans symbole

- Un `bsr`/`bra`/`bt`/`bf` du membre vers un décalage sans symbole (code statique) est admis si la
  cible dans l'image est un début de `functions.csv` et si le code de la statique (de son décalage au
  symbole suivant ; tranche jusqu'au début suivant, comme pour une fonction) est égal à cette fonction
  de l'image par la règle sans `@static` (pas d'imbrication ; `@base` admis).
- Une statique ainsi atteinte par une fonction acceptée compte elle-même :
  `// @equiv ADDR @static:SYM+0xOFF MODULE` (SYM : symbole qui précède la statique dans le membre).

Cas : `tcp_update_rto` = `@static:_TCP_Rawsend+0x734` (R10.1 `tcp`, 82 octets, littéral
`_tcp_backoff`) ; `gdfs_dirrec_set_current` = `@static:_gdFsReadWG+0x66[0x0:0x16]` (R11b
`gdfs_.obj.elf`).

### 3.3 Contre-épreuves

Réelles (`tests/mwshc/sdk/equiv_contre.equiv`) : les 4 de la phase 132, plus :

| Fonction | Règle | Écart |
|---|---|---|
| `gdFsInitG` 8C375B06 | `@static` | `bra` vers la statique R11b `_gdFsReadWG`+0x90 ; `gdfs_mount_disc` 8C3757CE n'a pas son code (externes et pointeurs différents) ; seul écart du membre R11b |
| `gdFsReinitG` 8C375C1A | `@static` | même statique, même écart |

Aucun refus réel ne tient à la seule règle `@base` : les trois littéraux sans base qui restent
(`AT_init`, `TcpIntervalTimerTaskFunc`, membres NETSDK104 `tcp_disp` C+0 et C+0x10) n'ont pas
d'ancre dans leur module, et leurs fonctions ont d'autres écarts. La base de R10.1 n'est pas empruntée
d'un kit à l'autre.

Synthétiques (`--check`, copie de l'image en mémoire) :

| Mutation | Résultat |
|---|---|
| 1 à 3 (phase 132) : opcode, `bsr` vers la fonction suivante, littéral nommé +4 (`mwSfdDestroy`) | refusées |
| 4. littéral `@base` +4 (`gdFsSetGlobalErrG` +0) | refusée |
| 5. appel `@static` vers la fonction suivante (`gdFsLoadDirG` +EE → `gdfs_mount_disc`) | refusée |
| 6. un mot de la statique changé (`gdfs_dirrec_set_current` +0) : l'appelant `gdFsLoadDirG` | refusée |

La mutation 3 ignore désormais les noms `@…`, pour garder sa cible de la phase 132.

### 3.4 Autres changements de l'outil

- Les sections ELF portent leur vrai nom (table `shstrtab`) et un indicateur NOBITS.
- `compare(..., base=True, static=True)` ; `section_bases`, `section_address`, `static_target` ;
  `Image.set_index` (index par module) ; en-tête des `.equiv` et docstring mis à jour.
- Les 7 fichiers `.equiv` sont régénérés (en-tête nouveau partout ; 3 fichiers gagnent des entrées).

## 4. Les « autre version » à vrai code différent (26)

Classement relu avec `bin/classify.py` et `bin/firstdiff.py` (premiers mots différents décodés,
brouillon seulement). Aucune n'entre : elles exigeraient une règle nouvelle.

| Cause | Nombre | Fonctions |
|---|---:|---|
| Registres ou pile seulement | 3 | `mwlSfdSleepDecSvr` (r2/r1 dès +0), `syG2DmaOpen` (r14/r7, case @4/@8), `syRtcAicaGetCount` (cadre de 20 contre 12 octets) |
| Constantes différentes | 5 | `syG2DmaSetPrm` (`mov #imm` +42 +58), `AT_init` (4 `mov.w`), `mwPlyInitSfdFx` (mot de pool +D8), `syG2Read` (2 mots de pool), `INI_AllocateBuffer` (`mov #imm` +2A ; et `_streambuf_area` à un autre décalage de BSG : tailles de tables différentes) |
| Disposition de `_pd_disp` | 2 | `pd_ftp_open` (déplacements +4), `pd_ftp_init` (champ `init` : appel ajouté) ; voir aussi `pd_ftp_send`, `_close`, `_getaddr` (§ 1) |
| Code inséré ou retiré (branchements internes décalés d'un point) | 9 | `mw_sfd_start_ex` (dès +10), `mwSfdExecTexSvrHndl` (+28), `mwSfdPause` (+3A), `mwPlySfdInit` (un `mov.w` de plus en +A), `mwPlySfdCreate` (+96), `mwPlyFinishSfdFx` (+E), `gdFsGetStatG` (+3C), `syRtcMakeAgeOfMoon` (+10), `TCP_Rawsend` (+278) |
| Réécrite dès le prologue | 4 | `mwPlyCreateSofdec` (+14), `mwSfdExecDecServer` (4 registres sauvés de moins, appel en tête), `mwPlyExecTexSvr` (+0), `AT_disp` (image de 0x14 octets contre 0x62) |
| Pool ou statiques placés autrement | 2 | `mwPlySetAudioSw` (code [0:0x10) égal ; mots +0x10 à +0x1A du membre = pool lu par des voisines, l'image y a le pool partagé du module), `gdFsReadWG` (membre de 0x39A octets avec statiques ; écart dès +66) |
| Plusieurs causes | 1 | `TcpIntervalTimerTaskFunc` (registres dès +4, `mov.w`, externes) |

Total 26. Les autres classes de docs/236 § 4 : littéraux sans nom 9 → 6 entrent (5 par les noms du
lot 4 de 132, `AT_apiCall` par `@base`), 3 `pd_ftp_*` refusées ; statique de données `gdFs` 4 → 4
entrent ; autre nom (`syRtcDbg*`) 2 → 2 entrent (lot 4 de 132) ; appel vers statique 4 → 2 entrent,
2 contre-épreuves. Statiques sans symbole (8 de la phase 132) : 2 entrent comme statiques appelées.

## 5. Points à trancher

1. **`pd_ftp`, autre version** : une règle « même code à la disposition d'une structure près »
   ferait entrer 5 fonctions. Je ne la propose pas : c'est du code différent (en-tête changé).
   `FUN_8c3d5bb4` est une fonction de ce `pd_ftp` absente des kits.
2. **Pool de fin de membre** : une fonction dont le code est égal mais dont le membre se termine par des
   mots de pool lus par d'autres fonctions (`mwPlySetAudioSw`) est refusée ; `_syRtcDbgWriteLog` est
   acceptée alors que ses mots +0x20 à +0x2C (masqués, non lus par l'image) ne sont pas ceux de
   l'image. Une règle commune serait : comparer jusqu'à la fin du code et du pool lus par la fonction.
   Il faudrait la définir avec sa contre-épreuve. Non fait.
3. **Relocations internes de la section admise par contenu** : pour `AT_apiCall`, les 56 relocations de
   la CSG de `tcp_disp` (table de dispatch) sont masquées. On pourrait les vérifier par nom.
4. **Intégration** : `sdk_equiv.py --check` dans `tools/rebuild.sh` (point 7 de docs/236 lot 3, toujours
   ouvert ; pas mon fichier). Un renommage de `globals.csv` change les `.equiv` : relancer `--write`.
5. **`tcp_disp` BSG** (`_tcb`, `_ucb`, `_icb`, `_mcb`, `_streambuf_area`) : `INI_AllocateBuffer` les
   lit ; base 8C5BAA38 pour les quatre premiers, mais `_streambuf_area` est décalé de −0x5DC dans
   l'image (autre version). Non nommés ; `ini_buffer_pool` (8C5BB698) est le `_icb` de R10.1 au même
   décalage, mais la preuve passe par une fonction refusée : laissé.
6. `README.md` (ligne d'état) cite encore « 59 » et 0,64 % pour `sdk_equiv` ; valeur actuelle : 75/4 912,
   0,85 % des octets. À mettre à jour à l'intégration (pas mon fichier).

## Auto-contrôle (graine 2026)

`bin/selfcheck.py` (repris de la phase 132, étendu à `@base` et `@static`) : 20 `@equiv` tirées au
hasard, relues sans `sdk_equiv.py`. Membre relu par `sysrof.functions` ou `mw_compare.parse_object` ;
les mots différents hors relocations doivent être listés, et les mots listés égaux doivent être des
règles de section ; `bsr`/`bra` : cible décodée = adresse listée, au nom de `functions.csv` (début de
fonction pour `@static`) ; `lit` : valeur lue = adresse listée ; `@base` : une seule base par module et
section ; `@static:` : code du membre au décalage égal à l'image. Résultat **20/20** (dont
`tcp_update_rto`, `AT_apiCall`, `gdFsExecServerG`, `gdFsOpenRangeG`), puis **75/75** sur toutes.

## Écarts aux règles

- Aucune variante, aucun `permute.py` ; balayages de script sous 300. Aucun processus tué.
- `coverage.py --no-append` seulement (`sdk_equiv 75/4912`, `sdk_equiv_bytes_pct 0.85`).
- Aucun désassemblage ni octet de bibliothèque dans le dépôt : décodages dans le brouillon.

## Fichiers modifiés

- `tools/sdk_equiv.py` : règles `@base` et `@static`, noms de sections ELF, mutations 4 à 6, textes.
- `tests/mwshc/sdk/equiv_*.equiv` : 7 fichiers régénérés ; `equiv_contre.equiv` : 2 contre-épreuves.
- `symbols/globals.csv` : 2 renommages, 3 ajouts, 4 confiances relevées, 1 note corrigée.
- `symbols/types/globals.h` : `typedef struct PdDisp`.
- Ce document.
- Pas touché : `tools/coverage.py`, `tools/mw_compare.py`, `tools/sdk_library_proofs.py`,
  `tools/rebuild.sh`, docs/45, `README.md`.
