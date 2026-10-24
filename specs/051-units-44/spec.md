# Feature Specification: Phase 52 — unités (Opus, sans budget)

**Feature Branch**: `051-units-44`

**Created**: 2026-10-24

**Status**: Ready (phase 51 close)

**Input**: enchaînement des phases ; alternance ; unités sur Opus sans budget d'appels.

## Contexte (fin de phase 51)

- recompilation : 7 848 fonctions, 36,98 %, 912 unités ([153]) ; l'impasse des constructeurs
  n'est pas générale ; 7 unités jamais tentées : `TShopJudgmentItemWindow` (2 980 octets),
  `TWindowFukidasi` (9 448), `TCameraModePlayer`, `TDisplayTest` (4 014), `TAdVMPlayer`,
  `TAdStartMenu`, `TObjCityMainWarpChallenge_8C264BFC`.

## User Stories

1. **US1 — Unités (P1)** : les 7 unités jamais tentées, constructeurs compris, les plus proches
   des fenêtres déjà prouvées d'abord (`TShopJudgmentItemWindow`).
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 37,4 % des octets recompilés ; ≥ 2 unités complètes nouvelles ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
