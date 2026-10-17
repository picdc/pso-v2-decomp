---
description: "Tâches de la phase 11 — pointeurs typés, classes anonymes, slots restants, lecture"
---

# Tasks: Phase 11 — pointeurs typés, classes anonymes, slots restants, lecture

**Input**: `specs/010-types-classes-reading/` ; conventions de [contracts/files.md](contracts/files.md).

## Phase 1: Setup (agent principal)

- [X] T001 Phase 10 close ; copies `build/ghidra-p11-{1..5}` ; mesure de départ

## Phase 2: Foundational

Aucune.

## Phase 3: US1 — Classes anonymes (P1) 🎯 MVP

- [ ] T002 [US1] `symbols/analysis-classes.csv` (≥ 100) lu par `tools/class_hierarchy.py` ;
  `tools/pso_gc_match.py` suit `class-hierarchy.csv` ; `docs/46-class-names.md`

## Phase 4: US2 — Lecteurs I et J (P2)

- [ ] T003 [P] [US2] Lecteur I (< 8C150000) → `build/p11-us2/names.csv` (≥ 500)
- [ ] T004 [P] [US2] Lecteur J (≥ 8C150000) → `build/p11-us3/names.csv` (≥ 500)

## Phase 5: US3 — Pointeurs typés (P3)

- [ ] T005 [P] [US3] `symbols/types/sdk.h` ; propagation dans `tools/signatures/` (+400) ;
  `docs/48-typed-pointers-2.md`

## Phase 6: US4 — Slots restants et recompilation (P4)

- [ ] T006 [P] [US4] `symbols/slot-names.csv` (+150 `_vNN`) ; `tests/mwshc/` (+20 unités ; P2.11,
  P6.9) ; `docs/49-slots-units.md`

## Phase 7: US5 — Compilateur et SDK (P5)

- [ ] T007 [P] [US5] Builds de `mwshc` et Katana SDK hors dépôt ; essais sur §9 ;
  `docs/50-toolchain-search.md`

## Phase 8: Intégration et polish (agent principal)

- [ ] T008 Patterns versés dans `docs/45` ; relectures ; fusions ; `docs/47` ; point fixe ;
  commits et push
- [ ] T009 Bilan SC-001 à SC-006 ; `README.md` (Avancement par `tools/progress.py`) ;
  `docs/journal.md` ; push ; enchaîner sur la phase 12

## Dependencies & Execution Order

T001 → (US1 ∥ I ∥ J ∥ US3 ∥ US4 ∥ US5) → T008 → T009.
