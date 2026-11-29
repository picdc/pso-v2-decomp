# Feature Specification: Phase 83 — îlots SHC

**Feature Branch**: `082-shc-2`

**Created**: 2026-11-29

**Status**: Ready (phase 82 close)

**Input**: enchaînement des phases ; quatre lots (l'utilisateur).

## Contexte (fin de phase 82)

- recompilation : 13 208 fonctions du jeu, 81,20 %, 1 010 unités ([185]).
- SHC est outillé (`tools/shc.sh`, `tests/mwshc/shc/`, docs/45 P9) : 5.1r13,
  `-cpu=sh4 -endian=little -fpu=single`. 32 fonctions d'îlots prouvées.
- Îlots SHC : ~1 150 fonctions, ~135 Ko, toutes nommées par les bibliothèques du SDK.

## User Stories

1. **US1 — libc et divers (P1)** : `hitachi_libc` (17/116), `scif` (1/6), `shc_misc_8C23C698`
   (15/26), `shc_misc_8C23E330` (0/63).
2. **US2 — Pile PPP/TCP d'ACCESS (P1)** : `access_ppp_tcp` (0/644), en deux moitiés
   (8C1F30F8-8C1FC1D7 et 8C1FC1D8-8C20631A).
3. **US3 — dricas_auth (P1)** : `dricas_auth` (0/298).

## Success Criteria

- **SC-001** : ≥ 83,0 % des octets recompilés ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 300 fonctions SHC prouvées ; au moins une unité SHC complète.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : usage par sous-agent relevé dans [186].
