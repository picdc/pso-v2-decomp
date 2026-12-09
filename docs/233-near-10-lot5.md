# 233 — Phase 129, lot 5 : bibliothèques SYSROF de NETSDK104

_Lot 5 de la phase 129. Les 12 bibliothèques Hitachi de NETSDK104 (`SHINOBI/LIB`) contre les îlots
SHC et `sdk_text`. Worktree `wt/p129-5`, branche `phase129-5`. 2026-12-09._

## Bilan

- **Îlots SHC** : `shc_matched` 1 124 → **1 142**/1 174 (+18), octets 86,48 % → **91,93 %**.
- **`sdk_text`** : `sdk_matched` 4 712 → **4 721**/4 894 (+9), octets 96,41 % → **96,60 %**.
- **27 preuves** `// @library netsdk104:LIB module`, 4 fichiers de `tests/mwshc/netsdk/`, 27/27 justes.
- **4 de plus en attente** (une ligne de `symbols/` chacune, § 5).
- Lecteur SYSROF neuf : `tools/sysrof.py`. Validé sur le kit R10.1 : 14 324 fonctions sur 14 332
  identiques à leur copie ELF (§ 1).
- `run_proofs.sh` : `netsdk/` + `sdk/` + `shc/katana_*` 29/29 ; `shc/` 135/135. `check_proofs_symbols
  --check` : 0 contradiction.
- Le lot 5 de la phase 128 avait conclu « aucun gain » d'après les versions des modules (1999). C'est
  faux pour ASK, IRC et PPP, et pour `os` de TCP : ces fonctions n'ont pas changé.

## 1. Format SYSROF (`tools/sysrof.py`)

Un enregistrement : octet de type, octet de longueur totale, corps, octet de contrôle (somme de tous
les octets = 0xFF). Bit 7 du type à 0 : le groupe continue dans l'enregistrement suivant. Une entrée
de 0C, 14 ou 20 peut chevaucher deux enregistrements. Un octet 0 remplit jusqu'au bloc de 256 octets
suivant. Entiers en gros-boutien ; le code SH est en petit-boutien.

| Type | Rôle | Champs reconnus |
|---|---|---|
| E0 | en-tête de bibliothèque | deux dates, `P032LBR2-MW#` |
| 62/E2 | répertoire des modules | date (12), bloc de début (2), nombre de blocs (2), nom |
| 64/E4 | répertoire des symboles | numéro de module (2), nom |
| EF | fin des répertoires | — |
| 80 | début de module | champs fixes |
| 84 | unité | date, version `0200`, nom, `SH` |
| 86 | outil | `C_SH` et sa date |
| 88 | section | attribut, adresse (4), taille (4), alignement (4), genre (0 code, 0x10 données), nom ; numérotées depuis 0 |
| 8C/0C | références externes | 0xC0, longueur, nom ; numérotées depuis 0 |
| 94/14 | définitions | section (2), genre (1 : 0 code, 0x20 données), valeur (4), nom |
| 9A | choix de section | numéro (4) |
| 9C/1C | données | 0x80, décalage (4), nombre (1), octets |
| A0/20 | relocations | 0x34/0x35, décalage (4), `18 08 10 08 08 08 00 08`, longueur L, expression (L - 1 octets), 0xFF |
| FF | fin de module | — |

- Expression en notation polonaise inverse : `00 nnnn` section, `02 nnnn` externe, `03 04 v` constante,
  `20` addition, `21` soustraction (seulement dans la libc SHC). Le mot relogé garde l'addende en place.
  NETSDK104 n'a que la forme simple (une section ou une externe, mot de 4 octets).
- Une fonction va de son symbole au symbole suivant de sa section (statiques et pool compris). Le code
  avant le premier symbole est la pseudo-fonction `@head:<premier symbole>`, comme en phase 128.
- Relocations rendues à `mw_compare.py` : externe par son nom (vérifiée si un `@sym` la nomme), même
  section en `@rel:` (vérifiée contre l'adresse), autre section masquée.
- Un contrôle faux existe dans `pwnet.lib` de R10.1 : la somme n'est vérifiée qu'en mode `strict`.
- **Validation** : chaque `Hitachi/*.lib` de R10.1 contre `Gnu/lib*.a` (même code, autre conteneur).
  14 332 fonctions : 14 324 identiques (relocations masquées), 6 sans symbole ELF du même nom, 2
  écarts d'étendue (`_kmyDMAGlobal` de kamui2 : données dans une section de code). Script :
  `scratch/p129/lot5/bin/validate.py`.
- Rien de la bibliothèque n'est copié dans le dépôt. Lecture seule ; aucun fichier de NETSDK104 n'est
  exécuté.

## 2. Branchement

- `tools/mw_compare.py` (ajouts) : `// @library netsdk104:LIB module`. `LIB` est cherché dans
  `$NETSDK104_DIR` (défaut `tools/external/netsdk104`), puis dans son sous-dossier
  `iso/NETWOR~1/SHINOBI/LIB` (disque extrait). `module` : nom du répertoire de la bibliothèque (`os`,
  `dic_main`). Le repli `_x` → `x` des `@sym` vaut aussi pour ces fichiers.
- `tools/run_proofs.sh` : `tests/mwshc/netsdk/*.c` dans la liste par défaut ; fichier sauté (SKIPPED)
  sans la bibliothèque. Vérifié avec `NETSDK104_DIR=/nonexistent`.
- `tools/match_units.py` (**hors liste du lot**, une ligne) : `not_counted()` compte aussi
  `netsdk104:`. Sans elle, ces preuves ne comptent ni dans `shc_matched` ni dans `sdk_matched`, et
  `check_proofs_symbols` ne les voit pas.

## 3. Classement par bibliothèque

Recherche de chaque fonction dans toute l'image, relocations masquées (ancre de 8 à 24 octets puis
comparaison entière ; fonctions de 8 octets au moins). Puis comparaison avec la fonction du même nom
de `functions.csv` (préfixe commun). « Début » : 16 octets communs au moins, ou la moitié.

| Bibliothèque | Identiques nouvelles | Identiques déjà prouvées | Début absent | Ambiguës | Début | Autre | Absentes |
|---|---:|---:|---:|---:|---:|---:|---:|
| ASK | 15 (+1 en attente) | 230 | 3 | — | — | — | 14 |
| ASKDIC | — | — | — | — | — | 4 | 1 |
| DMCAST | — | 13 | — | — | 2 | 14 | — |
| DNS | — | — | — | — | 1 | 7 | — |
| IRC | 1 | 7 | — | — | — | — | 77 |
| MAIL | — | — | — | — | — | — | 122 |
| MDMAPI | — | — | — | 1 | — | 26 | — |
| MODEM | — | 139 | 1 | 1 | 81 | 409 | 214 |
| NT_UTL | — | — | — | — | — | 21 | 5 |
| PPP | 2 | 115 | — | 2 | 19 | 40 | 11 |
| SOCKET | — | — | — | — | — | — | 98 |
| TCP | 9 | 152 | — | — | 29 | 63 | — |

- **ASK** : le kit n'a pas changé. 230 fonctions déjà prouvées par recompilation SHC sont aussi
  identiques à la bibliothèque (pas de nouvelle étiquette : ce serait un doublon). 15 nouvelles, plus
  `_api_movekh` en attente (§ 5).
- **TCP** : le module `os` (9 fonctions) est identique à NETSDK104 ; R10.1 ne le donnait pas. Les
  152 autres sont déjà prouvées par R10.1.
- **PPP** : deux statiques nouvelles, par tranches (`_DumpPacket[0x174:0x470]` = `pp_hdlc_encode`,
  `@head:_PP_doipcp_open[0x1E2:0x562]` = `pp_ipcp_check`). Les 115 autres sont déjà prouvées.
- **IRC** : `_wave_convert_to_internal_text` = `waveMail_convert_to_internal_text` (8C238FEA).
- **MODEM, DNS, MDMAPI, NT_UTL, ASKDIC** : autre version (1998-1999). `mdmAPI` 3.00 diffère partout.
- **MAIL, SOCKET** et 77 fonctions d'IRC : aucun nom ni octet commun avec l'image.
- **Ambiguës écartées** : `__init_vectors__Fv` (MODEM, 12 octets, 13 places) : en 8C36B654 le saut va
  à `mwMngPreInit`, la bibliothèque à `__init_fax_cl1_vectors__Fv` : autre fonction. `_mdmOptFinish`
  (8 octets, 331 places). `_PP_doipcp_address`/`_remote_address` : déjà prouvées.
- **MODEM `__SetMD_IER__6SCC_PCFP2Md`** : la fin est identique en 8C3E242A, mais la fonction de l'image
  commence 6 octets plus tôt (8C3E2424) : autre version, pas de preuve.

## 4. Preuves et `near` concernées

Fichiers : `tests/mwshc/netsdk/netsdk104_ask.c` (15), `netsdk104_irc.c` (1), `netsdk104_ppp.c` (2),
`netsdk104_tcp.c` (9). Relocations : 27 vérifiées sur 95 (`@sym` et même section), le reste masqué
(données, externes sans nom dans `symbols/`).

**Les 18 adresses SHC portent une `// near` dans `tests/mwshc/shc/`** (à passer en `// doublon`) :

| Adresse | Nom appliqué | Symbole de la bibliothèque | Fichier de la `near` |
|---|---|---|---|
| 8C1F332C | ask_connection_score | _setu_point | ask_score_rules.c |
| 8C1F3CF8 | ask_phrase_candidates | _get_kouholist | ask_candidates.c |
| 8C1F46FC | ask_reading_to_form | _trans_roman | ask_reading.c |
| 8C1F50B0 | ask_romaji_parse | _to_roman | ask_romaji.c |
| 8C1F560C | ask_can_connect | _goku_connect | ask_conn.c |
| 8C1F7A96 | ask_sjis_to_jis | _sjis2jis | ask_code.c |
| 8C1F7D88 | ask_sysdic_lookup | _main_snssyn | ask_sysdic.c |
| 8C1F7ECC | ask_dic_parse_words | _set_synref | ask_sysdic.c |
| 8C1F80A2 | ask_sysdic_lookup_exact | _main_getsyn | ask_sysdic.c |
| 8C1F8D4C | ask_number_format | _set_num | ask_sysdic.c |
| 8C1F9034 | comkan_kouho_kind | statique de tête d'`apinecnf` | ask_comkan.c |
| 8C1F91A8 | comkan_henkan | _comkan_henkan | ask_comkan.c |
| 8C1F9674 | ask_analyze | _henkan | ask_phrases.c |
| 8C1F9DD4 | ask_seg_find_phrases | _bs_check | ask_phrases.c |
| 8C1F9E7E | ask_extend_phrases | _make_bsmem (tranche 0 à 0xE6) | ask_phrases.c |
| 8C1FE684 | pp_hdlc_encode | statique dans _DumpPacket | ppp_ppp.c |
| 8C201A6E | pp_ipcp_check | statique de tête de `pppipcp` | ppp_pppipcp.c |
| 8C238FEA | waveMail_convert_to_internal_text | _wave_convert_to_internal_text | dricas_miniwave.c |

Fichier obtenu par `grep "near ADDR"` (l'adresse apparaît parfois ailleurs : appels, `@sym`).
Les 9 de `os` (TCP) n'ont pas de `near`.

## 5. En attente (lignes de `symbols/` nécessaires)

Fichier prêt : `scratch/p129/lot5/pending_ask.c` (4/4 justes avec `mw_compare.py`). À verser dans
`netsdk104_ask.c` une fois les lignes de symboles ajoutées :

- **8C1F5E2C** `_api_movekh` : nom appliqué `caseD_14` (générique) → contradiction `nom-generique`.
  Ligne de nom proposée (`sdk-analysis-names.csv`) : `8C1F5E2C,api_movekh,island-analysis,certain,nom
  de la preuve a l octet tests/mwshc/netsdk/netsdk104_ask.c (ASK.LIB module api68k de NETSDK104; phase
  129 docs/233)`.
- **Trois débuts absents** de `functions.csv`, déjà connus des sources SHC (`FUN_8C1F5536` dans
  ask_romaji.c, `FUN_8C1F55D4` dans ask_conn.c) :
  - 8C1F5536 `_del_kana_buf` (122 octets, module `roman`) ;
  - 8C1F55D4 statique de tête de `connect_` (30 octets, `@head:_goku_connect[0x0:0x1E]`) ;
  - 8C1F8CCC `_dic_setgaku` (54 octets, module `dic_main`).
  Chacun demande une ligne de début (et de nom) avant l'étiquette.

## 6. Points à trancher

1. Intégrer les 27 lignes de `../scratch/p129/lot5/lot5-rows.csv`.
2. `tools/match_units.py` : une ligne hors liste (compte `netsdk104:`), indispensable au gain.
3. Passer les 18 `near` du § 4 en `// doublon`.
4. § 5 : quatre preuves de plus avec une ligne de nom et trois débuts.
5. **Noms** : les 15 fonctions ASK ont un nom de bibliothèque (`_setu_point`, `_henkan`…) différent du
   nom appliqué (classés « à relire », non bloquants). Renommer ou non : à décider.
6. Garder `tools/external/netsdk104/` (15 Mo) : il sert maintenant aux preuves.

## Auto-contrôle (graine 2026)

20 étiquettes tirées au hasard parmi les 27, vérifiées sans `sysrof.py` ni `mw_compare.py`
(`scratch/p129/lot5/bin/selfcheck.py`, `python3 -I`) : marche brute des enregistrements, relocations
lues en entrées fixes de 18 octets, tranches recalculées. **20/20** identiques.

## Écarts et plafonds

- Aucune variante écrite, aucun `permute.py` : preuves par la bibliothèque seulement.
- Scripts (`compare.py`, `hits.py`, `gen.py`, `classify.py`, `validate.py`) lancés sans `-I` : ils
  importent les outils du worktree. Les bibliothèques sont lues comme données.
- `tools/match_units.py` modifié hors liste (§ 2).
- Aucun pattern pour docs/45 (pas de recompilation).

## Fichiers

- Neufs : `tools/sysrof.py`, `tests/mwshc/netsdk/netsdk104_{ask,irc,ppp,tcp}.c`, ce document.
- Modifiés : `tools/mw_compare.py` (ajouts), `tools/run_proofs.sh`, `tools/match_units.py` (une ligne).
- Hors dépôt : `../scratch/p129/lot5/` (scripts, `lot5-rows.csv`,
  `pending_ask.c`, résultats JSON).
