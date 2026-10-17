---
description: "Tâches de la phase 8 — lecture à grande échelle, unités et types de pointeurs"
---

# Tasks: Phase 8 — lecture à grande échelle, unités et types de pointeurs

**Input**: `specs/007-reading-at-scale/` ; conventions de [contracts/files.md](contracts/files.md).

## Phase 1: Setup (agent principal)

- [X] T001 Phase 7 close ; copies `build/ghidra-p8-{1..6}` ; mesure de départ

## Phase 2: Foundational

Aucune.

## Phase 3: US1 — Unités (P1) 🎯 MVP

- [X] T002 [US1] ≥ 75 nouvelles unités complètes `tests/mwshc/units/` ; `symbols/proofs.csv`
- [X] T003 [US1] Étude du blocage de l'ordre de `this` ; `docs/31-units-2.md`

## Phase 4: US2 — Lecteurs C et D (P2)

- [X] T004 [P] [US2] Lecteur C (< 8C150000) → `build/p8-us2/names.csv` (≥ 500)
- [X] T005 [P] [US2] Lecteur D (≥ 8C150000) → `build/p8-us3/names.csv` (≥ 500)

## Phase 5: US3 — Champs (P3)

- [X] T006 [P] [US3] `symbols/analysis-fields.csv` (+300) ; `class_layouts --check` à 0 ;
  `docs/33-field-roles-2.md`

## Phase 6: US4 — Pointeurs typés (P4)

- [X] T007 [P] [US4] Règles a/b/c dans `tools/signatures/` ; ≥ 400 `void *` typés ;
  `check_types` à 0 ; `docs/34-typed-pointers.md` — fait : 342 paramètres (+ 12 retours), objectif 400 non atteint (docs/34 §5)

## Phase 7: US5 — Globales (P5)

- [X] T008 [P] [US5] `symbols/globals.csv` (+120) ; `check_globals` à 0 ; `docs/35-globals-2.md`

## Phase 8: Intégration et polish (agent principal)

- [X] T009 Relectures (5 échantillons de 20) ; fusion des lecteurs ; `docs/32-analysis-names-3.md` ;
  intégration ; point fixe ; commits et push
- [X] T010 Bilan SC-001 à SC-006 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ C ∥ D ∥ US3 ∥ US4 ∥ US5) → T009 → T010.
