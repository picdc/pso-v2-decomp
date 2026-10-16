---
description: "Tâches de la phase 7 — unités recompilées, noms et signatures par analyse, dette"
---

# Tasks: Phase 7 — unités recompilées, noms et signatures par analyse, dette

**Input**: `specs/006-units-signatures-debt/`

**Conventions** : formats [contracts/files.md](contracts/files.md) ; documentation en français ;
copies `build/ghidra-p7-N` ; sous-agents sans commit ; propriété des fichiers selon
[plan.md](plan.md).

## Phase 1: Setup (agent principal)

- [X] T001 Phase 6 close et poussée ; copies `build/ghidra-p7-{1..5}` ; mesure de départ

## Phase 2: Foundational

Aucune.

## Phase 3: User Story 1 — Unités complètes (P1) 🎯 MVP

- [X] T002 [US1] `tools/match_units.py` (unités complètes/partielles d'après
  `symbols/translation-units.csv` et les `@addr` qui passent) ; colonne `units_complete` de
  `tools/coverage.py`
- [X] T003 [US1] Sources `tests/mwshc/units/*.cpp` : ≥ 3 unités complètes, ≥ 250 nouvelles
  fonctions à la main ; `symbols/proofs.csv`
- [X] T004 [US1] `docs/28-units.md`

## Phase 4: User Story 2 — Lecteur A (P2)

- [ ] T005 [P] [US2] ≥ 400 noms (< 8C150000) → `build/p7-us2/names.csv` ; notes
  `build/p7-us2/notes.md`

## Phase 5: User Story 2 — Lecteur B (P2)

- [ ] T006 [P] [US2] ≥ 400 noms (≥ 8C150000) → `build/p7-us3/names.csv` ; notes
  `build/p7-us3/notes.md`

## Phase 6: User Story 3 — Signatures (P3)

- [X] T007 [P] [US3] `symbols/analysis-signatures.csv` (≥ 500) ; fusion dans `tools/gen_types.py`
- [X] T008 [US3] `check_types` à 0 ; test `ApplyTypes.java` sur `build/ghidra-p7-4` ; mesure
- [X] T009 [US3] `docs/30-signatures.md`

## Phase 7: User Story 4 — Dette (P4)

- [x] T010 [P] [US4] Points 1 à 8 de research R4 dans les générateurs ; `rebuild.sh` régénère
  `gen_types`
- [x] T011 [US4] `docs/19-open-points.md` : section phase 7 (statut et preuve par point)

## Phase 8: Intégration et polish (agent principal)

- [X] T012 Relectures (3 échantillons de 20) ; fusion des lots de noms dans
  `symbols/analysis-names.csv` ; `docs/29-analysis-names-2.md` ; intégration dette → signatures
  → noms → unités ; point fixe ; commits et push
- [X] T013 Bilan SC-001 à SC-005 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ lecteur A ∥ lecteur B ∥ US3 ∥ US4) → T012 → T013.
