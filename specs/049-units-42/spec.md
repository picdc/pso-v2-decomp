# Feature Specification: Phase 50 — unités (Opus, sans budget)

**Feature Branch**: `049-units-42`

**Created**: 2026-10-24

**Status**: Ready (phase 49 close)

**Input**: enchaînement des phases ; alternance ; unités sur Opus sans budget d'appels.

## Contexte (fin de phase 49)

- recompilation : 7 804 fonctions, 36,48 %, 910 unités ([151]) ; les 11 unités jamais tentées
  ont toutes un constructeur (impasse des registres, [120], [130] § 4.1) ; partielles et trous :
  `TEF_LensFlare`, `str_TItemCondition`, `subcommand_handlers_8C1951DC`, gaps 8C0C526C et
  8C0422CC, `TObjPlayerEnding`, `str_can_t_create_ADXT_BGM_d`.

## User Stories

1. **US1 — Unités (P1)** : méthodes hors constructeur des 11 unités jamais tentées (unités
   partielles assumées : chaque fonction prouvée compte) ; un nouvel essai ciblé sur l'impasse des
   constructeurs si une idée neuve apparaît (sinon ne pas y revenir).
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 36,9 % des octets recompilés ; `check_proofs_symbols` et `run_proofs.sh`
  complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
