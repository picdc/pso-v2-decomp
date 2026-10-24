# Feature Specification: Phase 51 — globales (quinzième lot)

**Feature Branch**: `050-globals-15`

**Created**: 2026-10-24

**Status**: Ready (phase 50 close)

**Input**: enchaînement des phases ; alternance ; un sous-agent Sonnet.

## Contexte (fin de phase 50)

- 5 435 globales, 97,51 % des accès `DAT_` (1 122 jetons, 746 adresses) ; 81 noms de position ;
  noms locaux déclarés en `@sym` par les unités et absents de `globals.csv` (positions de
  fenêtres 8C3170D4, 8C3170DC, 8C32584C, 8C325854 ; 8C3170CC découpée en trois `Vec2`) et ceux de
  [151], [153].

## User Stories

1. **US1 — Noms des unités (P1)** : reporter dans `globals.csv` les globales nommées en `@sym` par
   les sources prouvées de `tests/mwshc/units/` et absentes du fichier (type exact de la source).
2. **US2 — Nouvelles globales (P2)** : `DAT_` restants, noms de rôle seulement.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 40 globales reportées des unités ; ≥ +40 nouvelles ; ≥ 97,8 % des accès
  `DAT_` ; contrôles verts ; 0 échec ; échantillon ≥ 18/20.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
