# Feature Specification: Phase 86 — deux lots SHC, deux lots mwshc

**Feature Branch**: `085-mix-3`

**Created**: 2026-11-30

**Status**: Ready (phase 85 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 85)

- recompilation : 13 249 fonctions du jeu, 83,07 %, 1 010 unités ([188]).
- Îlots SHC : 410/1 153 fonctions, 19,50 % des octets.

## User Stories

1. **US1 — Pile PPP/TCP (P1, lot 1)** : `pppcon`, `pppchap`, `ppp` (membres R10.1 identiques,
   P9.112), objet de `PP_doppp_close` / `PP_doppp_active`, `pppapi`, `pk_drv`, `mdmAPI_`,
   `mdm_scif_*`.
2. **US2 — ntInf et ASK (P1, lot 2)** : `shc_misc_8C23E330` (comparer à `nt_inf.obj` de
   `nt_utl.elf.lib`) ; ASK (scores, candidats, romaji, connexions, `caseD_*`).
3. **US3 — mwshc (P1, lots 3 et 4)** : `TBoss1Dragon`, `TBoss2DeRolLe` ; `TObjPlayer`,
   `TObjAction`, `TNpcPlayer`.

## Success Criteria

- **SC-001** : ≥ 84,0 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 24 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [189].
