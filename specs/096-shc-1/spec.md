# Feature Specification: Phase 97 — îlots SHC seulement

**Feature Branch**: `096-shc-1`

**Created**: 2026-12-03

**Status**: Ready (phase 96 close)

**Input**: choix de l'utilisateur après la phase 96 : « SHC seulement ». Le jeu reste à ~87,9 % ;
la phase porte sur les îlots SHC.

## Contexte (fin de phase 96)

- Recompilation : 13 399 fonctions du jeu, 87,86 %, 1 015 unités ([199]).
- Îlots SHC : 706/1 153 fonctions, 38,08 % des octets.
- Jamais tentées : `dricas_auth` 37 (8,2 Ko) ; `access_ppp_tcp` 47 (8,7 Ko : ASK 31 —
  `caseD_*`, dictionnaire, segments — et DHCP 16) ; libc presque épuisée en C.
- Balayage des options épuisé (seul `-size` compte, P9.580) ; aucune `near` périmée.

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : les 37 fonctions jamais tentées (fin de X.509, magasin,
   SSL 3, miniwave) et les `near` proches des fichiers `dricas_*`.
2. **US2 — ASK (P1, lot 2)** : `caseD_13` à `caseD_25` d'`ask_dispatch`, dictionnaire système et
   utilisateur, segments (31 fonctions).
3. **US3 — DHCP, PPP et modem (P1, lot 3)** : 16 fonctions DHCP jamais tentées ; `near` proches
   de `ppp_*.c` et `mdm_*.c` (`go_wait`, `go_delay`, `WaitStringConnect` à 2 octets).

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu ne baisse pas (≥ 87,86 %).
- **SC-002** : ≥ 40 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [200] (fonctions et jetons par lot).
