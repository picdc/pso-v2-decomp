---
description: "Tâches de la phase 9 — résidu du SDK, lecture et recompilation, suite"
---

# Tasks: Phase 9 — résidu du SDK, lecture et recompilation, suite

**Input**: `specs/008-sdk-residue-reading/` ; conventions de [contracts/files.md](contracts/files.md).

## Phase 1: Setup (agent principal)

- [X] T001 Phase 8 close ; copies `build/ghidra-p9-{1..5}` ; mesure de départ

## Phase 2: Foundational

Aucune.

## Phase 3: US1 — Unités (P1) 🎯 MVP

- [ ] T002 [US1] ≥ 60 unités, ≥ 250 fonctions à la main ; `symbols/proofs.csv` ; `docs/36-units-3.md`

## Phase 4: US2 — Lecteurs E et F (P2)

- [ ] T003 [P] [US2] Lecteur E (< 8C150000) → `build/p9-us2/names.csv` (≥ 500)
- [ ] T004 [P] [US2] Lecteur F (≥ 8C150000) → `build/p9-us3/names.csv` (≥ 500)

## Phase 5: US3 — Champs (P3)

- [ ] T005 [P] [US3] `symbols/analysis-fields.csv` (+400) ; `docs/38-field-roles-3.md`

## Phase 6: US4 — Résidu du SDK (P4)

- [ ] T006 [P] [US4] `symbols/sdk-analysis-names.csv` (≥ 250) lu par `tools/name_functions.py` ;
  étiquettes corrigées ; `docs/39-sdk-residue.md`

## Phase 7: Intégration et polish (agent principal)

- [ ] T007 Relectures ; fusion des lecteurs ; `docs/37-analysis-names-4.md` ; intégration ; point
  fixe ; commits et push
- [ ] T008 Bilan SC-001 à SC-005 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ E ∥ F ∥ US3 ∥ US4) → T007 → T008.
