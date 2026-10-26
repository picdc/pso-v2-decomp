# Feature Specification: Phase 61 — unités partielles (Opus, sans budget)

**Feature Branch**: `060-units-60`

**Created**: 2026-10-26

**Status**: Ready (phase 60 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 60)

- recompilation : 8 320 fonctions, 41,89 %, 931 unités ([163]) ; `TBoss3VoloptP01` 15/25 (six
  états et deux techniques jamais écrits) ; `TTecProjectileBase` (constructeurs) et
  `TTecBarta_move_along_ground` jamais tentés ; recensement des partielles à au plus 4 manques
  épuisé pour les manques jamais tentés.

## User Stories

1. **US1 — Partielles (P1)** : `TBoss3VoloptP01`, `TTecProjectileBase`/`TTecBarta`, puis
   recensement des partielles à 5–10 manques jamais tentés, les plus petites d'abord, puis les
   plus grosses fonctions jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 42,3 % des octets recompilés ; ≥ 2 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
