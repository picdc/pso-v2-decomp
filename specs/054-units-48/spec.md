# Feature Specification: Phase 55 — unités partielles (Opus, sans budget)

**Feature Branch**: `054-units-48`

**Created**: 2026-10-24

**Status**: Ready (phase 54 close)

**Input**: enchaînement des phases ; unités en priorité (les globales rendent peu).

## Contexte (fin de phase 54)

- recompilation : 7 985 fonctions, 38,50 %, 1 183 unités : 919 complètes, 264 partielles, 0
  jamais tentée ([157]) ; partielles aux plus gros manques : `TFogEditor` (1 048 octets),
  `TWindowDD_WS_ScrollBar` (802), `TItemWpnDoubleCanon` (650, impasse depuis la phase 25),
  `quest_opcodes` (630), `TAdGuideButton`, `TAdSerialRegister`, `TAdSerialEntry` (~590 chacune).

## User Stories

1. **US1 — Partielles (P1)** : classer les 264 partielles par octets manquants
   (`python3 tools/match_units.py`), tenter d'abord les fonctions jamais essayées des plus gros
   manques ; impasses connues sautées (docs/138 à 157).
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 38,9 % des octets recompilés ; ≥ 3 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
