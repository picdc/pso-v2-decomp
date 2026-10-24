# Feature Specification: Phase 56 — unités partielles (Opus, sans budget)

**Feature Branch**: `055-units-50`

**Created**: 2026-10-24

**Status**: Ready (phase 55 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 55)

- recompilation : 8 052 fonctions, 38,93 %, 922 unités complètes, 261 partielles ([158]) ; les
  manques des plus grosses partielles sont des impasses déjà tentées ; pistes de [158] : fin de
  `TWindowMessageLog` (8C226234..8C226D14), `TObjNpcBase` (8C120550..8C121590, 14 fonctions,
  3 352 octets) ; P8.119 à relire.

## User Stories

1. **US1 — Partielles (P1)** : fonctions jamais tentées des partielles, en commençant par les
   pistes de [158] ; recenser les autres fonctions jamais tentées (adresse absente des docs
   140 à 158 et de toute source) et les classer par taille.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 39,3 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
