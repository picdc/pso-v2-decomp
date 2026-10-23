# Feature Specification: Phase 48 — unités (Opus, sans budget)

**Feature Branch**: `047-units-40`

**Created**: 2026-10-23

**Status**: Ready (phase 47 close)

**Input**: enchaînement des phases ; décision de l'utilisateur (phase 46) : les phases d'unités
repartent sans budget d'appels (« Repasse à l'ancienne limite si ça permet de mieux avancer »).

## Contexte (fin de phase 47)

- recompilation : 7 761 fonctions, 35,84 %, 907 unités ([149]) ; piste sans constructeur :
  `unit_8C0524FC` (collisions, 5 876 octets, 19 fonctions, jamais tentée), `unit_8C01D8D4`
  (manettes, 2 014 octets) ; `TEF_LensFlare_render` (1 370 octets, non tenté).

## User Stories

1. **US1 — Unités (P1)** : `unit_8C0524FC`, puis `unit_8C01D8D4`, `TEF_LensFlare`, puis grosses
   unités jamais tentées.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 36,3 % des octets recompilés ; ≥ 2 unités complètes nouvelles ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
