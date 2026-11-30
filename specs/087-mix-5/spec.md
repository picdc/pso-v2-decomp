# Feature Specification: Phase 88 — deux lots SHC, deux lots mwshc

**Feature Branch**: `087-mix-5`

**Created**: 2026-11-30

**Status**: Ready (phase 87 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 87)

- recompilation : 13 287 fonctions du jeu, 84,73 %, 1 010 unités ([190]).
- Îlots SHC : 495/1 153 fonctions, 24,36 % des octets.

## User Stories

1. **US1 — Pile PPP/TCP (P1, lot 1)** : `pppapi`, `pk_drv`, `mdm_scif_*` ; `near` de `ppp` et
   `mdmAPI_` ; ASK.
2. **US2 — libc et dricas (P1, lot 2)** : `_fmtin` / `_fmtout` et le reste de `hitachi_libc` ;
   ASN.1/X.509, magasin racine, protocole SSL de `dricas_auth`.
3. **US3 — mwshc (P1, lots 3 et 4)** : Shinowa, `TPlayerBattleCtrl`, `TLockOnCursor`,
   `TObjEneRe2Flower`, `TObjEneBm5Wolf`, `TTecCtrl` ; `TWindowDD` (`build_text_*`), Canadin,
   DeRolLe, PanBARA, `TWindowBase`, `TWindowKeyBoardSoft`, `loaders`.

## Success Criteria

- **SC-001** : ≥ 85,3 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 27 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [191].
