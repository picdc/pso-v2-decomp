# Feature Specification: Phase 20 — cohérence preuves ↔ symboles, signatures, unités, champs

**Feature Branch**: `019-consistency-signatures-units`

**Created**: 2026-10-19

**Status**: Ready (phase 19 close)

**Input**: enchaînement des phases demandé par l'utilisateur.

## Contexte (fin de phase 19)

- 20 010 fonctions (charge utile MAINANA retirée), 98,5 % nommées ; 309 `FUN_` classés ([88]) ;
- 4 961 fonctions recompilées, 16,01 % des octets du jeu ; blocages listés en [80], [87] ;
- 14 714 signatures (73,5 %) ; 23 méthodes hors `TObject` rejetées par la synthèse, 6 `this`
  encore `void *` ([86]) ; ≈ 4 970 `void *` sans indice ([77]) ;
- contradictions relevées entre preuves et noms : 8C193188 (`page_counter_draw` prouvé, nommé
  `TWindowBase_draw_texture`), 8C19A130, frontière d'unité autour de 8C1F1A00 ([87]) ;
  8C010768 bloqué par une entrée spéculative de `method-names.csv` ;
- faits « dumps-patched » en attente de dumps hors ligne ([85]).

## User Stories

1. **US1 — Cohérence preuves ↔ symboles (P1)** : balayage systématique des 4 961 preuves : nom
   `@addr`/`@sym` contre le nom appliqué, classe de `this`, frontières d'unités contre
   `translation-units.csv` ; corrections et règle outillée (contrôle dans le pipeline).
2. **US2 — Signatures (P2)** : méthodes rejetées, `this` restants, paramètres par les
   appelés typés ; ≥ 75 %.
3. **US3 — Unités (P3)** : +30 unités, ≥ 17 %.
4. **US4 — Champs (P4)** : +400 champs, priorité aux classes de jeu (ennemis, boss, joueur),
   hors quads.
5. **US5 — Flycast (conditionnelle)** : dumps hors ligne pour lever les faits « dumps-patched ».

## Success Criteria

- **SC-001** : 100 % des preuves contrôlées ; contradictions corrigées ou justifiées ; contrôle
  automatique vert dans `rebuild.sh`.
- **SC-002** : ≥ 75 % de fonctions avec signature ; `check_types` vert.
- **SC-003** : ≥ 30 unités ; ≥ 17 % des octets recompilés.
- **SC-004** : ≥ 400 champs dont ≥ 200 hors écrans frontaux ; échantillon ≥ 18/20.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] sur les dumps.
