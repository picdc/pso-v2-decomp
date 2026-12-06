# 226 — Phase 122, lot 7 : fonctions des îlots SHC identiques aux bibliothèques ELF du kit

_Lot outilleur de la phase 122. Worktree `wt/p122-7`, branche `phase122-7`, base `5910b983`, plus
les outils du lot 5 (copiés). 2026-12-06. Brouillon : `scratch-7/` (non versionné)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Fonctions non prouvées des îlots SHC (hors lot 5) | 95 dans les îlots ; 26 de `hitachi_libc` traitées par le lot 5, reste 69 |
| Identiques à l'octet à une bibliothèque de `Gnu/` | **5** (dont `fabsf`, ajoutée à la demande de l'agent principal) |
| Prouvées (`@library katana:`) | **5/5** |
| Proches mais différentes | 5 (même nom dans la bibliothèque ; autre version du membre) |
| `shc_matched` (sans le lot 5) | 1 080 → **1 085/1 175** ; octets 79,98 % → **80,95 %** |
| Avec le lot 5 (estimation) | 1 105 + 5 = 1 110/1 175 |
| Contradictions (`check_proofs_symbols.py`) | 0 |
| Recensement `sdk_text` | 3 417 fonctions sur 4 881 identiques à un membre (≥ 8 octets), 3 400 sous le même nom |
| Patterns versés dans docs/45 | aucun (pas de séquence de compilateur nouvelle) |

## 1. Méthode

1. Copie des outils du lot 5 (`mw_compare.py`, `run_proofs.sh`, `match_units.py`,
   `check_proofs_symbols.py`, `translation_units.py`). Aucun autre changement d'outil.
2. Balayage (script de brouillon, non versionné) : chaque fonction de chaque membre ELF des 43
   archives et des 26 objets `.obj` de `tools/external/katana-sdk-r10.1/Gnu/` (14 386 fonctions)
   est lue par `mw_compare.parse_object(local_relocs=True)`. Mots relogés masqués ; bourrage final
   (`nop`, zéros) ignoré pour la recherche. Le plus long segment non masqué sert d'ancre ; chaque
   occurrence paire dans `build/baserom.bin` est vérifiée octet à octet. 116 603 occurrences.
3. Croisement avec les fonctions des îlots (`shc_functions()` de `tools/coverage.py` :
   `access_ppp_tcp`, `dricas_auth`, `hitachi_libc`, `scif`, `shc_misc_*`) : occurrence au début
   exact d'une fonction non prouvée.
4. Recherche par nom : pour chaque fonction non prouvée, le symbole de même nom dans les membres,
   comparé à l'image (cause de l'écart).
5. Occurrences uniques (un seul emplacement dans l'image), d'au moins 16 octets, à une adresse qui
   n'est pas un début de functions.csv : débuts manquants.
6. Preuve : `@library katana:Gnu/LIB membre` et `@addr`, relocations nommées vérifiées par `@sym`
   (adresses de `symbols/functions.csv` et `symbols/globals.csv`, jamais lues dans l'image).

Les courtes fonctions identiques par hasard (`rts ; nop`, épilogues) ne prouvent rien : elles
apparaissent à des dizaines d'adresses. Le balayage les écarte par la taille et l'unicité.

## 2. Tableau par bibliothèque (îlots)

| Bibliothèque | Membre | Trouvées identiques | Prouvées | Différentes (cause) |
|---|---|---:|---:|---|
| libdns | dns.obj.elf | 1 (`8C1FBEEC ADNS_Initialize`, 100 o., sans relocation) | 1 | — |
| libppp | ppp.obj.elf, pppcon.obj.elf | 2 (`8C1FEA7C ppp_recv` 580 o. ; `8C200CDC WaitStringConnect` 372 o.) | 2 | `8C1FF362 ppp_is_abort` (pppapi) : 4 octets, 4 `mov.l @(disp,pc)` décalés de 4 (pool partagé du membre avec une entrée de plus dans la bibliothèque) ; `8C1FF410 ppp_open_sub` (pppapi) : 99 octets, autre code |
| libmdmapi | mdmAPI_.obj.elf | 0 | 0 | `8C2048D4 mdmOpen` : 1 octet, déplacement d'un `bsr` vers une fonction locale (le membre de l'image a une autre disposition) |
| libwave | miniwave.obj.elf | 1 (`8C239576 waveMail_guess_kanji_code`, 444 o., sans relocation) | 1 | `8C2387E4 waveMail_strlen` : 2 octets, deux `mov.l` vers le pool partagé en fin de membre, placé ailleurs ; `8C238FEA waveMail_convert_to_internal_text` : 1 386 octets, autre code |
| libsh4nlfzn | _fabsf.obj.elf | 1 (`8C12CAF8 fabsf`, 76 o. avec le pool, jusqu'à `_fmtin` 8C12CB44) | 1 | — (les 26 autres : lot 5) |
| autres (38 archives) | — | 0 | 0 | — |

Relocations : `ppp_recv` 9/26 vérifiées (`PP_ComRead`, `memset`, `memcpy`, `PP_len_p`,
`PP_trim_mbuf`, `dbPrint`, `PP_ComLineSence`, `PPP_ConnectionStatus`, `PP_fcstab`) ;
`WaitStringConnect` 4/13 (`PP_GetTimeLow`, `memset`, `memmove`, `PP_strnicmp`) ; `fabsf` 1/1
(`__errno`). Les autres pointent vers les sections `.data`/`.bss`/chaînes du membre (symbole de
section sans nom) : masquées.

Les sources C de ces fonctions restent `near` dans leurs fichiers (`dns.c`, `ppp_ppp.c`,
`ppp_pppcon.c`, `dricas_miniwave.c`, `dricas_kanji_code.c`) : non modifiés.

Non retenu : `8C23859C UA_Query` (4 octets, `rts ; nop`) est identique à ~120 fonctions vides du
kit. Ce n'est pas une identité de membre.

Sans équivalent dans le kit (ni code identique ni nom) : les 64 autres. ASK (`ask_*`, `comkan_*`,
`caseD_14`), DHCP (`dhc_*`), `pp_hdlc_encode`, `pp_ipcp_check`, `mdm_scif_get_comm_state*`, toute la
pile SSL/X.509/DES/MD5 de `dricas_auth`, `ua_auth_query`, `wave_strstr_nocase_substring`,
`TFontSmallLobby_dtor`. Ces modules ne sont pas livrés dans `Gnu/` du kit R10.1.

Débuts manquants dans les îlots : aucun hors lot 5 (`8C12C408 __quick_strcmp1`, déjà traité ;
une occurrence dans `__in_coss` est un hasard de masquage).

## 3. Recensement `sdk_text` (compte seulement, aucune preuve)

Zone `8C34D000-8C418C84` hors charge utile MAINANA (`8C407A58-8C40B4FC`), 4 881 fonctions de
functions.csv.

| Catégorie | Fonctions |
|---|---:|
| Identiques au début exact, ≥ 8 octets, membre au moins aussi long (relocations masquées) | **3 417** |
| dont même nom (préfixes `r10.`/`r11.lib*.a.` retirés) | 3 400 |
| dont nom différent | 17 (15 hasards de ≤ 14 octets ; 2 `FUN_`, ci-dessous) |
| Identiques mais < 8 octets (non significatif) | 508 |
| Sans occurrence au début (autre version, bornes, code hors kit) | 956 (906 de ≥ 8 octets) |

Par bibliothèque (3 417) : libninja 901, libsofdec 674, libmodem 553, libshinobi 534, libsg_mw 210,
libtcp 209, libcri_adxs 187, libsg_sd 136, libsofdecfx 8, strt2.obj 3, libkamui2 1, libdmcast 1.

Bornes à revoir (même nom au début, membre plus court que functions.csv) : 5.
`8C37ECB0 pdVmsLcdBlt` (208 contre 60), `8C38F3A0 njTexMemCopy` (160 contre 10 ; le membre a
sept fonctions), `8C391DCC njLoadTextureLN` (3 138 contre 40), `8C3A6804
njCnkSetSimpleMultiLightVector` et `8C3D0FB0 njCnkSetEasyMultiLightVector` (56 contre 4).

Débuts absents de functions.csv (occurrence unique, ≥ 32 octets) : 6 sûrs.
`8C37EADC pdVmsLcdBltAsmFlipV`, `8C37EB0E pdVmsLcdBltAsmFlipH`, `8C37EB3A pdVmsLcdBltAsmFlipHV`,
`8C37EB66 pdVmsLcdBltAsm` (membre assembleur `lcdasm_.obj.elf` de libshinobi, entre `pdLcdExit` et
`pdVmsLcdWrite`), `8C38F3AA njTexMemCopy32` (dans `njTexMemCopy`), `8C391DF4 njLoadFileTexture`
(3 584 octets, jusqu'à `njLoadMemoryTexture` 8C392BF4). Une septième (`8C35D8B6`, `mwGscExecServer`)
est un hasard de masquage.

## 4. Lignes de noms proposées (non appliquées)

Aucune contradiction de nom dans les îlots. Deux fonctions `FUN_` de `sdk_text` sont identiques à
un membre de libninja, avec leurs trois relocations d'accord avec les noms existants
(`_nj_current_ctx_` 8C58CFDC dans globals.csv, `kmProcessVertexRenderState` 8C3C80A0,
`kmSetVertexRenderState` 8C3C8860). Lignes pour `symbols/sdk-analysis-names.csv` :

```
8C39EBD4,njFadeDisable,sdk-island,probable,[semantic] zone SDK; libninja.a njFadeDisable_.obj.elf (R10.1 Gnu) identique a l octet (48 o. avec le pool); relocations _nj_current_ctx_ kmProcessVertexRenderState kmSetVertexRenderState d accord; phase 122 docs/226-near-3-lot7.md
8C39EC04,njFadeEnable,sdk-island,probable,[semantic] zone SDK; libninja.a njFadeEnable_.obj.elf (R10.1 Gnu) identique a l octet (48 o. avec le pool); relocations _nj_current_ctx_ kmProcessVertexRenderState kmSetVertexRenderState d accord; phase 122 docs/226-near-3-lot7.md
```

Débuts manquants de `sdk_text` (§ 3), même format, si l'agent principal veut les ajouter (hors
mission « compte seulement ») :

```
8C37EADC,pdVmsLcdBltAsmFlipV,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet; debut absent de functions.csv; phase 122 docs/226-near-3-lot7.md
8C37EB0E,pdVmsLcdBltAsmFlipH,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet; debut absent de functions.csv; phase 122 docs/226-near-3-lot7.md
8C37EB3A,pdVmsLcdBltAsmFlipHV,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet; debut absent de functions.csv; phase 122 docs/226-near-3-lot7.md
8C37EB66,pdVmsLcdBltAsm,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet; debut absent de functions.csv; phase 122 docs/226-near-3-lot7.md
8C38F3AA,njTexMemCopy32,sdk-island,probable,[semantic] zone SDK; libninja.a njTexMemCopy_.obj.elf (R10.1 Gnu) identique a l octet; debut interne a njTexMemCopy dans functions.csv; phase 122 docs/226-near-3-lot7.md
8C391DF4,njLoadFileTexture,sdk-island,probable,[semantic] zone SDK; libninja.a njLoadTextureLN_.obj.elf (R10.1 Gnu) identique a l octet (3584 o.); debut interne a njLoadTextureLN dans functions.csv; phase 122 docs/226-near-3-lot7.md
```

Variable : la table `_PP_fcstab` de libppp est `ppp_hdlc_crc_table` (8C2EC790) dans
`symbols/globals.csv`. Même rôle ; nom non changé. La preuve l'appelle `PP_fcstab` dans son `@sym`.

## 5. Fichiers

Nouveaux (aucun fichier existant de tests/mwshc modifié) :

- `tests/mwshc/shc/katana_libdns.c` (1 `@addr`)
- `tests/mwshc/shc/katana_libppp.c` (2)
- `tests/mwshc/shc/katana_libwave.c` (1)
- `tests/mwshc/shc/katana_libsh4nlfzn_extra.c` (1, `fabsf`)
- `docs/226-near-3-lot7.md`

Copiés du lot 5 sans changement : `tools/mw_compare.py`, `tools/run_proofs.sh`,
`tools/match_units.py`, `tools/check_proofs_symbols.py`, `tools/translation_units.py`.

Lignes de `symbols/proofs.csv` : `scratch/p122/lot7-rows.csv` (5, format de `runtime_lib.c`).

## 6. Vérifications

- `python3 tools/mw_compare.py` sur les quatre fichiers : 5/5 MATCH.
- `tools/run_proofs.sh tests/mwshc/shc/katana_lib*.c` : 0 échec ; avec
  `KATANA_SDK_DIR=/nonexistent` : fichiers sautés (SKIPPED), code 0.
- `tools/run_proofs.sh` complet : 0 échec (§ 8).
- `python3 tools/check_proofs_symbols.py` : 0 contradiction.
- `python3 tools/coverage.py --no-append` : `shc_matched` 1 085/1 175, 80,95 % (1 080, 79,98 %
  sans ces fichiers ; les outils du lot 5 sont présents, son fichier de preuve non).

## 7. Auto-contrôle

20 éléments (graine 2026) : les 5 preuves et 15 fonctions tirées parmi les 3 400 identiques de
même nom du recensement `sdk_text`. Extraction indépendante de `mw_compare.py` (`sh-elf-ar x`,
`sh-elf-objdump -t`, `sh-elf-objcopy -j <section>`, `sh-elf-objdump -r`), comparaison à l'image
hors mots relogés : **20/20 identiques**. Note : les membres compilés par SHC rangent le code dans
la section `PSG`, pas `.text` ; le premier essai du contrôle, limité à `.text`, était vide pour
ces 15 et a été refait.

## 8. Suite complète

`tools/run_proofs.sh` complet (lancé avant la création de `katana_libsh4nlfzn_extra.c`) : 1 383
fichiers, 1 383 conformes, **0 échec**, 0 erreur ; recompilées 15 025, « runtime library » 48
(44 Metrowerks + 4 Katana) ; relocations 72 490 sur 74 192 vérifiées. Le fichier `fabsf`, passé
seul ensuite : 1/1, 0 échec, 1 relocation sur 1 vérifiée.
