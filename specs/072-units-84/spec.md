# Feature Specification: Phase 73 — finir les six unités neuves de la phase 72, puis une unité neuve par lot

**Feature Branch**: `072-units-84`

**Created**: 2026-11-28

**Status**: Ready (phase 72 close)

**Input**: enchaînement des phases ; trois lots, comme en phase 72 (usage deux fois moindre pour la
même durée, [175]).

## Contexte (fin de phase 72)

- recompilation : 10 787 fonctions du jeu, 60,19 %, 1 001 unités ([175]).
- Six unités neuves de la phase 72 à deux à neuf fonctions de la fin, travail encore frais (le même
  lot les reprend, avec son document).
- Les reprises de fonctions déjà en impasse ne rapportent presque rien (phases 71 et 72).

## User Stories

1. **US1 — Finir les unités de la phase 72 (P1)** : deux par lot, celles du même lot en phase 72.
   Objectif : les compléter (`@unit`).
2. **US2 — Une unité neuve par lot (P2)** : `TObjEneNanoDrago`, `TWindowKeyBoardBase`, `TOMine`
   (~8 Ko de manques chacune).
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 61,5 % des octets recompilés ; ≥ 3 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [176].
