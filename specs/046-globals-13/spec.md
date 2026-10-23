# Feature Specification: Phase 47 — globales (treizième lot)

**Feature Branch**: `046-globals-13`

**Created**: 2026-10-23

**Status**: Ready (phase 46 close)

**Input**: enchaînement des phases ; un sous-agent Sonnet.

## Contexte (fin de phase 46)

- 5 257 globales, 96,45 % des accès `DAT_` (1 601 jetons, 936 adresses) ; 128 noms de position
  restants ([148]) ; tables de flottants typées `u32` (ex. 8C345FD0, valeur 0x42240000 = 41,0).

## User Stories

1. **US1 — Types flottants (P1)** : retyper en `f32` les globales `u32` dont tous les accès sont
   flottants (`fmov.s`, `lds … fpul`, constantes IEEE plausibles dans pso-ram.bin).
2. **US2 — Nouvelles globales (P2)** : `DAT_` restants les plus cités, noms de rôle seulement
   (plus de noms de position) ; jamais d'adresse de `data-tables.csv`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : types flottants corrigés (nombre mesuré) ; ≥ +80 globales nommées par rôle ;
  ≥ 97 % des accès `DAT_` ; `check_globals`, `data_tables --check`, `check_proofs_symbols` verts ;
  0 échec ; échantillon ≥ 18/20.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
