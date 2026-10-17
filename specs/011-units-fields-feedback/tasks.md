---
description: "Tâches de la phase 12 — unités par compilateur, champs, classes et slots, retour des preuves"
---

# Tasks: Phase 12

**Input**: `specs/011-units-fields-feedback/` ; conventions de [contracts/files.md](contracts/files.md).

## Phase 1: Setup (agent principal)

- [ ] T001 Phase 11 close ; copies `build/ghidra-p12-{1..5}` ; mesure de départ

## Phase 3: US1 — Unités par compilateur (P1) 🎯 MVP

- [ ] T002 [US1] Écritures prêtes, famille `TItemWpn*`, `@compiler` ; `docs/52-units-5.md`

## Phase 4: US2 — Lecteurs K et L (P2)

- [ ] T003 [P] [US2] Lecteur K (< 8C150000) → `build/p12-us2/names.csv` (≥ 500)
- [ ] T004 [P] [US2] Lecteur L (≥ 8C150000) → `build/p12-us3/names.csv` (≥ 500)

## Phase 5: US3 — Champs (P3)

- [ ] T005 [P] [US3] `symbols/analysis-fields.csv` (+400) ; `docs/54-field-roles-5.md`

## Phase 6: US4 — Classes et slots (P4)

- [ ] T006 [P] [US4] `analysis-classes.csv` (+60) ; `slot-names.csv` (+100 `_vNN`) ; `docs/55-classes-slots.md`

## Phase 7: US5 — Retour des preuves et SDK (P5)

- [ ] T007 [P] [US5] Contradictions docs 49/50 ; `sdk.h` R11b/2.20 ; `docs/56-proof-feedback-2.md`

## Phase 8: Intégration et polish (agent principal)

- [ ] T008 Patterns versés dans docs/45 ; relectures ; fusions ; `docs/53` ; point fixe ; commits
- [ ] T009 Bilan SC-001 à SC-006 ; README ; journal ; push

## Dependencies & Execution Order

T001 → (US1 ∥ K ∥ L ∥ US3 ∥ US4 ∥ US5) → T008 → T009.
