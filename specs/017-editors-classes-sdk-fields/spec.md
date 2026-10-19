# Feature Specification: Phase 18 — éditeurs de débogage, classes, zone SDK, champs

**Feature Branch**: `017-editors-classes-sdk-fields`

**Created**: 2026-10-19

**Status**: Ready (phase 17 close)

**Input**: enchaînement des phases demandé par l'utilisateur (« Passe à la prochaine phase
lorsque celle-ci est terminée »).

## Contexte (fin de phase 17)

- 20 019 fonctions, 96,4 % nommées (95,2 % des octets) ; restent 723 `FUN_`, dont **502 dans la
  zone SDK et les îlots** (8C280000 et au-delà) et 221 dans le jeu ;
- 104 noms structurels, 30 vtables anonymes (dont vt8C28D304 / vt8C28D358, noms proposés par
  [79] : `TFlashClearScreen`, `TPasswordEntryScreen`) ; les méthodes de `TMaterialFade*` prennent
  `void *` ([76]) ;
- 14 253 signatures, 3 303 champs ;
- 4 749 fonctions recompilées, 14,18 % des octets du jeu ; gros éditeurs de débogage non prouvés
  (`TFogEditor` 8 Ko, `TParticleEditor`, `TCameraEditor`, `TItemMagEditor` ≈ 4 Ko) et deux
  éditeurs de pose partiels ([78]).

## User Stories

1. **US1 — Unités (P1)** : éditeurs de débogage et autres gros blocs ; +30 unités, ≥ 15 %.
2. **US2 — Zone SDK et îlots (P2)** : les 502 `FUN_` de la zone SDK : appariement aux
   bibliothèques disponibles (R10.1, R11b, 2.00J), lecture avec la documentation ([61], [67]).
3. **US3 — Classes et `this` (P3)** : vtables anonymes restantes, noms structurels, `this` typé des
   méthodes encore en `void *` (TMaterialFade*), avec renommage cohérent des unités `vt8C…`.
4. **US4 — Champs (P4)** : +400 champs, priorité aux classes nommées ou typées en phases 16-17.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 30 unités ; ≥ 15 % des octets recompilés.
- **SC-002** : ≥ 200 fonctions de la zone SDK nommées ; `named_pct` ≥ 97 %.
- **SC-003** : ≥ 10 vtables nommées ; noms structurels < 80 ; `match_units --check` à 0.
- **SC-004** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes.
