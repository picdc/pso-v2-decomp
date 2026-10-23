# Feature Specification: Phase 46 — unités (Opus, budget)

**Feature Branch**: `045-units-38`

**Created**: 2026-10-23

**Status**: Ready (phase 45 close)

**Input**: enchaînement des phases ; consigne d'économie (un sous-agent, 80 appels) ; leçon de la
phase 44 : les unités restent sur Opus.

## Contexte (fin de phase 45)

- recompilation : 7 755 fonctions, 35,72 %, 906 unités ; les unités jamais tentées font toutes
  plus de 2 000 octets ([147]) ; partielles et trous à finir : `unit_8C1C85FC` (3/5),
  `subcommand_handlers_8C1951DC` (14/16), 8C0C526C (17/23), 8C0422CC (11/17),
  `str_TItemCondition` (13/15), `str_can_t_create_ADXT_BGM_d` (13/14).

## User Stories

1. **US1 — Unités (P1)** : finir les partielles et les trous (fonctions non tentées d'abord),
   puis grosses unités jamais tentées ; 10 essais au plus par fonction.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 36,0 % des octets recompilés ; ≥ 2 unités complétées ; `check_proofs_symbols`
  et `run_proofs.sh` complets verts ; budget tenu.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
