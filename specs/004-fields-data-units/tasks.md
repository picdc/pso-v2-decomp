---
description: "Tâches de la phase 5 — champs nommés, données typées, unités de traduction, propagation"
---

# Tasks: Phase 5 — champs nommés, données typées, unités de traduction, propagation

**Input**: `specs/004-fields-data-units/`

**Conventions** :
- formats : [contracts/files.md](contracts/files.md) ;
- documentation en français ;
- copies `build/ghidra-p5-N` ;
- les sous-agents ne commitent pas ;
- `class_layouts.py` appartient au chantier US1, `name_functions.py` au chantier US4, et
  `gen_sources.py` au chantier US3 pendant la phase.

## Phase 1: Setup (agent principal)

- [X] T001 Clôturer la phase 4 (point fixe, bilan SC-001 à SC-006, README, journal, push),
  puis créer les copies `build/ghidra-p5-{1..4}` et enregistrer `coverage.py phase5-start`

## Phase 2: Foundational

Aucune.

## Phase 3: User Story 1 — Champs nommés (P1) 🎯 MVP

- [ ] T002 [US1] `tools/field_names.py` : flot handler → objet (handlers typés de
  `signatures.csv`, objet obtenu via `player_array`/`get_player_by_id`…), structures newserv
  confrontées aux dumps (fichier personnage `char_file_part1/2` ↔ `TObjPlayer`), accesseurs
  nommés → `symbols/field-names.csv`
- [ ] T003 [US1] Fusion dans `tools/class_layouts.py` : le nom remplace `f_XXXX`, avec contrôle
  du type et de la largeur, et `--check` toujours à 0 erreur ; mesure des champs nommés et de
  leurs occurrences dans l'export (copie `build/ghidra-p5-1`)
- [ ] T004 [US1] `docs/20-field-names.md` avec un échantillon de 20 relu (graine 2026)

## Phase 4: User Story 2 — Tables de données (P2)

- [X] T005 [P] [US2] `tools/data_tables.py` : formats newserv en variante DC v2, recherche dans
  l'image avec les valeurs des fichiers `system/` de newserv → `symbols/data-tables.csv` +
  `symbols/types/data.h`
- [X] T006 [US2] `tools/ghidra/ApplyDataTables.java` (label + type de tableau ; ne pas écraser
  les labels de confiance supérieure), testé sur `build/ghidra-p5-2`
- [X] T007 [US2] `docs/21-data-tables.md`

## Phase 5: User Story 3 — Unités de traduction (P3)

- [X] T008 [P] [US3] `tools/translation_units.py` → `symbols/translation-units.csv`
  (indices R3)
- [X] T009 [US3] Intégration dans `tools/gen_sources.py` : les fichiers sont nommés par unité ;
  `--check` reste à 100 % ; la part du code « plage brute » est mesurée
- [X] T010 [US3] `docs/22-translation-units.md`

## Phase 6: User Story 4 — Propagation contrôlée (P4)

- [ ] T011 [US4] Règles de propagation dans `tools/name_functions.py` (appelant sémantique
  unique, rôle déterminable) ; échantillon de 20 par règle ; une règle sous 18/20 est
  désactivée
- [ ] T012 [US4] Test sur `build/ghidra-p5-4` (`ApplyFunctionNames.java`), mesure
- [ ] T013 [US4] `docs/23-name-propagation.md`

## Phase 7: Intégration et polish (agent principal)

- [ ] T014 Intégrer US2, US1, US4 puis US3 ; passages jusqu'au point fixe ; mesure ; commits
  et push par chantier
- [ ] T015 Bilan SC-001 à SC-005 ; `README.md` ; `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ US2 ∥ US3 ∥ US4) → T014 → T015.
