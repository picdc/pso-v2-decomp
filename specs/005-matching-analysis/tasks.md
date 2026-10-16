---
description: "Tâches de la phase 6 — recompilation à l'identique, nommage par analyse, rôles des champs, globales"
---

# Tasks: Phase 6 — recompilation à l'identique, nommage par analyse, rôles des champs, globales

**Input**: `specs/005-matching-analysis/`

**Conventions** :
- formats : [contracts/files.md](contracts/files.md) ;
- documentation en français ;
- copies `build/ghidra-p6-N` ;
- les sous-agents ne commitent pas ;
- propriété exclusive pendant la phase : `tests/mwshc/`, `mw_compare.py`, `run_proofs.sh`,
  `coverage.py`, `proofs.csv` → US1 ; `name_functions.py`, `analysis-names.csv` → US2 ;
  `field_names.py`, `class_layouts.py`, `analysis-fields.csv` → US3 ; `globals.csv`,
  `types/globals.h`, `check_globals.py` → US4.

## Phase 1: Setup (agent principal)

- [X] T001 Vérifier la clôture de la phase 5 (arbre propre, poussé), mesurer
  `coverage.py --no-append`, créer `build/ghidra-p6-2` et `build/ghidra-p6-4`

## Phase 2: Foundational

Aucune.

## Phase 3: User Story 1 — Recompilation à l'identique (P1) 🎯 MVP

- [ ] T002 [US1] `tools/match_candidates.py` → `build/match-candidates.csv` (taille, classe,
  types connus, flottants, appels)
- [ ] T003 [US1] En-têtes partagés `tests/mwshc/include/` ; sources par classe
  `tests/mwshc/<classe>.cpp` jusqu'à ≥ 100 fonctions recompilées ; ≥ 3 contre-épreuves ;
  `symbols/proofs.csv` complété
- [ ] T004 [US1] `tools/coverage.py` : colonnes `matched` et `matched_bytes_pct`
- [ ] T005 [US1] `docs/24-matching.md` (méthode, écarts non résolus, recettes de
  correspondance mwshc)

## Phase 4: User Story 2 — Fonctions pivots par analyse (P2)

- [ ] T006 [P] [US2] Lecture des fonctions anonymes par appels décroissants →
  `symbols/analysis-names.csv` (≥ 400, note d'indices)
- [ ] T007 [US2] Fusion dans `tools/name_functions.py` (priorités du contrat) ; test sur
  `build/ghidra-p6-2` (`ApplyFunctionNames.java`) ; mesure
- [ ] T008 [US2] `docs/25-analysis-names.md`

## Phase 5: User Story 3 — Rôles des champs (P3)

- [ ] T009 [P] [US3] Lecture des champs les plus accédés → `symbols/analysis-fields.csv`
- [ ] T010 [US3] Fusion dans `tools/field_names.py` ; `class_layouts.py` puis `--check` à 0
  erreur ; mesure (≥ 500 champs, ≥ 60 noms de type remplacés)
- [ ] T011 [US3] `docs/26-field-roles.md`

## Phase 6: User Story 4 — Globales (P4)

- [ ] T012 [P] [US4] Classement des globales par références ; pointeurs vers fichiers de
  paramètres ; `symbols/globals.csv` + `symbols/types/globals.h` (≥ 150)
- [ ] T013 [US4] `tools/check_globals.py` à 0 sur les 23 dumps ; test `ApplyGlobals.java`
  sur `build/ghidra-p6-4`
- [ ] T014 [US4] `docs/27-globals.md`

## Phase 7: Intégration et polish (agent principal)

- [ ] T015 Relire un échantillon de 20 par chantier (US2, US3, US4 ; graine 2026) ;
  intégrer US4, US3, US2 puis US1 ; passages jusqu'au point fixe ; commits et push par
  chantier
- [ ] T016 Bilan SC-001 à SC-005 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ US2 ∥ US3 ∥ US4) → T015 → T016.
