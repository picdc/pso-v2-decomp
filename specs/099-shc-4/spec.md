# Feature Specification: Phase 100 — îlots SHC, `near` proches (suite)

**Feature Branch**: `099-shc-4`

**Created**: 2026-12-04

**Status**: Ready (phase 99 close)

**Input**: choix de l'utilisateur après la phase 96 : « SHC seulement ».

## Contexte (fin de phase 99)

- Jeu : 13 399 fonctions, 87,86 %, 1 015 unités (inchangé).
- Îlots SHC : 820/1 153 fonctions, 49,47 % des octets ([202]).
- `near` restantes : `dricas_*` 118, `ask_*` 94, PPP/modem/libc 77.

## User Stories

1. **US1 — `dricas_*` non repris (P1, lot 1)** : `dricas_des.c`, `dricas_md5.c`, `dricas_bn*`,
   `dricas_x509*`, `dricas_ua.c` ; RC4 (2 octets).
2. **US2 — ASK (P1, lot 2)** : fichiers `ask_*` hors dictionnaire (analyse, candidats, scores,
   phrases, segments) ; `ask_dic_learn_word`, `ask_dic_open` (2 octets).
3. **US3 — PPP, modem, libc (P1, lot 3)** : `ntInfSummerTime`/`ntInfExternalModem` (cinq
   voisines), `pp_ipcp_check`, `get_comm_state*` ; libc jamais tentée en C.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu ne baisse pas (≥ 87,86 %).
- **SC-002** : ≥ 52 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [203] (fonctions et jetons par lot).
