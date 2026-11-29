# Feature Specification: Phase 85 — deux lots SHC, deux lots mwshc

**Feature Branch**: `084-mix-2`

**Created**: 2026-11-30

**Status**: Ready (phase 84 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 84)

- recompilation : 13 223 fonctions du jeu, 81,81 %, 1 010 unités ([187]).
- Îlots SHC : 327/1 153 fonctions, 14,80 % des octets.

## User Stories

1. **US1 — Pile PPP/TCP (P1, lot 1)** : objets restants (`pk_drv`, `ppp`, `pppapi`, `pppchap`,
   `pppcon`, `pppipcp`, `ppplcp`, `slhc`, `mdmAPI_`, `mdm_scif_*`), guidés par les membres R10.1
   identiques (P9.112).
2. **US2 — ASK (P1, lot 2)** : partie ASK de la première moitié d'`access_ppp_tcp` (~230
   fonctions ; `ask_dispatch` entière) et `shc_misc_8C23E330` (ntInf).
3. **US3 — mwshc (P1, lots 3 et 4)** : `TBoss1Dragon` ; `TObjPlayer`, `TObjAction`, `TNpcPlayer`.

## Success Criteria

- **SC-001** : ≥ 82,3 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 20 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [188].
