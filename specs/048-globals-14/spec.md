# Feature Specification: Phase 49 — globales (quatorzième lot)

**Feature Branch**: `048-globals-14`

**Created**: 2026-10-24

**Status**: Ready (phase 48 close)

**Input**: enchaînement des phases ; alternance unités / globales ; un sous-agent Sonnet.

## Contexte (fin de phase 48)

- 5 337 globales, 97,08 % des accès `DAT_` (1 318 jetons, 854 adresses) ; 128 noms de position
  restants ([148]) ; impasses de [150] : tables entrelacées, tampons du modem, vtables sans classe.

## User Stories

1. **US1 — Noms de position (P1)** : renommer par rôle ceux des 128 dont l'usage est devenu
   lisible (export régénéré, globales voisines nommées depuis) ; sinon laisser.
2. **US2 — Nouvelles globales (P2)** : `DAT_` restants, noms de rôle seulement ; jamais
   d'adresse de `data-tables.csv`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 40 renommées ; ≥ +60 globales ; ≥ 97,5 % des accès `DAT_` ; contrôles verts ;
  0 échec ; échantillon ≥ 18/20.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
