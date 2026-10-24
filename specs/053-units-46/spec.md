# Feature Specification: Phase 54 — unités (Opus, sans budget)

**Feature Branch**: `053-units-46`

**Created**: 2026-10-24

**Status**: Ready (phase 53 close)

**Input**: enchaînement des phases ; unités en priorité (rendement des globales décroissant).

## Contexte (fin de phase 53)

- recompilation : 7 913 fonctions, 37,76 %, 916 unités ([155]) ; jamais tentées :
  `TCameraModePlayer` (4 218 octets), `TObjCityMainWarpChallenge_8C264BFC` (3 916, base
  `TObjAreaWarp`), `TWindowFukidasi` (9 448) ; partielles : `TWindowStatus` (11/12),
  `TShopItemListWindow` (8/9), `TEF_LensFlare` (constructeur), `TObjPlayerEnding` (constructeur),
  `str_TItemCondition`, `subcommand_handlers_8C1951DC`, `str_can_t_create_ADXT_BGM_d`.

## User Stories

1. **US1 — Unités (P1)** : les 3 jamais tentées ; puis les constructeurs restés en impasse
   (`TEF_LensFlare_create`, `TObjPlayerEnding`), à revoir à la lumière de la phase 50.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 38,3 % des octets recompilés ; ≥ 2 unités complètes nouvelles ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
