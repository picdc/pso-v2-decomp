# Feature Specification: Phase 89 — deux lots SHC, deux lots mwshc

**Feature Branch**: `088-mix-6`

**Created**: 2026-11-30

**Status**: Ready (phase 88 close)

**Input**: enchaînement des phases ; partage choisi par l'utilisateur en phase 84.

## Contexte (fin de phase 88)

- recompilation : 13 310 fonctions du jeu, 85,33 %, 1 011 unités ([191]).
- Îlots SHC : 538/1 153 fonctions, 26,65 % des octets.

## User Stories

1. **US1 — ASK et PPP (P1, lot 1)** : ASK restant ; `ppp_open_sub` (5 `near` de `pppapi` derrière).
2. **US2 — dricas et libc (P1, lot 2)** : magasin racine de `dricas_auth` (un objet de 20
   fonctions), ASN.1/X.509 ; `_in_*`, `_log10`, `strtol` de la libc.
3. **US3 — mwshc (P1, lots 3 et 4)** : Shinowa, Bm5Wolf, `TTecCtrl`, DarkGunner, Re2Flower,
   `TLockOnCursor` ; `TWindowDD`, Canadin, `TItemMag`, `TWindowSubComCard`, `TObjWarpBoss`,
   DeRolLe.

## Success Criteria

- **SC-001** : ≥ 86,0 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 29 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [192].
