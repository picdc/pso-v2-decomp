# Feature Specification: Phase 98 — îlots SHC seulement (suite)

**Feature Branch**: `097-shc-2`

**Created**: 2026-12-03

**Status**: Ready (phase 97 close)

**Input**: choix de l'utilisateur après la phase 96 : « SHC seulement ».

## Contexte (fin de phase 97)

- Jeu : 13 399 fonctions, 87,86 %, 1 015 unités (inchangé).
- Îlots SHC : 749/1 153 fonctions, 42,42 % des octets ([200]).

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : couche d'enregistrement SSL 3 (12 fonctions,
   8C236BF0-8C2376DC), fin de miniwave (8C238FEA et 5 fonctions), `ua_auth_query`,
   `wave_gmtime`.
2. **US2 — ASK (P1, lot 2)** : `ask_dic_lookup` (390 contre 358) et `ask_dic_parse_words`
   (198 contre 178) à leur taille, puis le dictionnaire (13 fonctions) ; segments derrière
   `ask_analyze` et `ask_seg_find_words`.
3. **US3 — PPP, modem, DNS (P1, lot 3)** : `near` proches de `ppp_*.c`, `mdm_*.c`, `dns.c` ;
   `dhc_build_*`, `state_renew`/`rebind`.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu ne baisse pas (≥ 87,86 %).
- **SC-002** : ≥ 45 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [201] (fonctions et jetons par lot).
