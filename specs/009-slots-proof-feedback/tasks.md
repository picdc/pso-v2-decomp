---
description: "Tâches de la phase 10 — rôles des slots virtuels, retour des preuves, lecture"
---

# Tasks: Phase 10 — rôles des slots virtuels, retour des preuves, lecture

**Input**: `specs/009-slots-proof-feedback/` ; conventions de [contracts/files.md](contracts/files.md).

## Phase 1: Setup (agent principal)

- [X] T001 Phase 9 close ; copies `build/ghidra-p10-{1..6}` ; mesure de départ

## Phase 2: Foundational

Aucune.

## Phase 3: US1 — Unités (P1) 🎯 MVP

- [ ] T002 [US1] ≥ 50 unités (≥ 2 fonctions), ≥ 250 à la main ; `docs/40-units-4.md`

## Phase 4: US2 — Lecteurs G et H (P2)

- [ ] T003 [P] [US2] Lecteur G (< 8C150000) → `build/p10-us2/names.csv` (≥ 500)
- [ ] T004 [P] [US2] Lecteur H (≥ 8C150000) → `build/p10-us3/names.csv` (≥ 500)

## Phase 5: US3 — Slots virtuels (P3)

- [ ] T005 [P] [US3] `symbols/slot-names.csv` (≥ 120) lu par `tools/pso_gc_match.py` ;
  `docs/42-slot-names.md`

## Phase 6: US4 — Retour des preuves (P4)

- [ ] T006 [P] [US4] Inventaire et corrections dans les générateurs ; `docs/43-proof-feedback.md`

## Phase 7: US5 — Champs (P5)

- [ ] T007 [P] [US5] `symbols/analysis-fields.csv` (+400) ; `docs/44-field-roles-4.md`

## Phase 8: Intégration et polish (agent principal)

- [ ] T008 Vérifier que les patterns nouveaux des chantiers sont versés dans
  `docs/45-codegen-patterns.md` ; relectures ; fusions ; `docs/41-analysis-names-5.md` ; point fixe ; commits et push
- [ ] T009 Bilan SC-001 à SC-006 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ G ∥ H ∥ US3 ∥ US4 ∥ US5) → T008 → T009.
