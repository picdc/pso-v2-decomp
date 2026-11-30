# Feature Specification: Phase 87 — deux lots SHC, deux lots mwshc

**Feature Branch**: `086-mix-4`

**Created**: 2026-11-30

**Status**: Ready (phase 86 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 86)

- recompilation : 13 257 fonctions du jeu, 83,78 %, 1 010 unités ([189]).
- Îlots SHC : 466/1 153 fonctions, 22,73 % des octets.

## User Stories

1. **US1 — Pile PPP/TCP (P1, lot 1)** : lever les 5 vrais écarts de `pppchap` et `pppcon` (ils
   décalent 14 `near` au code identique) ; objet `ppp` (membre R10.1 identique) ; `pppapi`,
   `pk_drv`, `mdmAPI_`, `mdm_scif_*`.
2. **US2 — ASK, netinfus, dricas (P1, lot 2)** : ASK restant ; premier objet ntInf (netinfus,
   0/7) ; grands entiers et ASN.1 de `dricas_auth`.
3. **US3 — Grosses fonctions mwshc (P1, lots 3 et 4)** : `TBoss1Dragon`, `TBoss2DeRolLe`,
   `TWindowDD` (`build_text_*`), `TObjEneMe1Canadin` ; `TObjEnePanBARA` (levier `change_state`),
   `TBoss3VoloptP02`, `TObjEneMe3Shinowa`, `TPlayerBattleCtrl`, `TObjEneDubchik`.

## Success Criteria

- **SC-001** : ≥ 84,5 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 26 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [190].
