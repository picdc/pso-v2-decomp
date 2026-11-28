# Feature Specification: Phase 72 — trois lots : finir des partielles proches, deux unités neuves par lot

**Feature Branch**: `071-units-82`

**Created**: 2026-11-28

**Status**: Ready (phase 71 close)

**Input**: enchaînement des phases ; l'utilisateur demande moins de sous-agents en parallèle après
une nouvelle limite d'usage (« utilise moins d'agents, on voit ce que ça donne »).

## Contexte (fin de phase 71)

- recompilation : 10 554 fonctions du jeu, 58,68 %, 1 001 unités ([174]).
- Les reprises de partielles coûtent cher (~12 k jetons par fonction en phase 71) ; les unités
  neuves rapportent 28 à 34 fonctions chacune.
- 47 partielles sans fichier d'unité, de ~7 Ko de manques chacune (hors `TOMineIcon01..04`, `scif`).

## User Stories

1. **US1 — Unités neuves (P1)** : deux par lot, les six plus petites sans fichier : `TObjCMAssignMenu`,
   `TRaderMapCore`, `TItemWeapon`, `TObjEneDubchik`, `TObjTombstone`, `TBoss4Type2`.
2. **US2 — Partielles proches (P2)** : deux partielles de la phase 71 par lot, à une à trois
   fonctions de la fin, dont la fonction restante n'a pas été tentée (`TObjCMSprCharSelBG`,
   `TObjEneLappy`, `TObjEnePackBase_8C0E3A94`, `TObjEneGyaranzo`, `TPhotonLine`, `TWindowSubComCard`).
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 60,0 % des octets recompilés ; ≥ 3 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent et usage total relevés dans [175], comparés aux six lots des
  phases 69 à 71 (jetons par fonction, durée, limite d'usage atteinte ou non).
