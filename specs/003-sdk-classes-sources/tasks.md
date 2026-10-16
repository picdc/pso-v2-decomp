---
description: "Tâches de la phase 4 — SDK, layouts de classes, arborescence de sources, points ouverts"
---

# Tasks: Phase 4 — SDK nommé, layouts de classes, arborescence de sources, points ouverts

**Input**: `specs/003-sdk-classes-sources/`

**Conventions** :
- formats : [contracts/files.md](contracts/files.md) ;
- documentation en français ;
- copies `build/ghidra-p4-N` par sous-agent ;
- pas de commit par les sous-agents.

## Phase 1: Setup (agent principal)

- [X] T001 Clôturer la phase 3 (T020 : double reconstruction, bilan, push), puis créer les
  copies `build/ghidra-p4-{1..4}` et enregistrer `python3 tools/coverage.py phase4-start`

## Phase 2: Foundational

Aucune : les chantiers sont indépendants. Les bornes (US4) sont intégrées en premier.

## Phase 3: User Story 1 — SDK nommé avec certitude (P1) 🎯 MVP

- [ ] T002 [US1] Récupérer, hors dépôt, dans `../misc/katana-sdk-r10.1/`, les bibliothèques
  `Lib/Mwerks/` et `Lib/Gnu/` du SDK R10.1 (Kochise/dreamcast-docs, commit `58027aeb…`), avec
  leurs sha256 ; ne versionner que le script de récupération ou la liste
- [ ] T003 [US1] Écrire `tools/match_sdk_libs.py` : extraction des fonctions de chaque membre
  (ELF : sections, symboles, relocations), recherche exacte avec masque dans la zone SDK et
  dans les îlots → `symbols/sdk-matches.csv` (uniques et exactes) ; statistiques par
  bibliothèque ; confrontation avec les noms CRC existants
- [ ] T004 [US1] Application : `tools/ghidra/ApplySdkMatches.java` ou réutilisation documentée
  d'un script existant ; test sur `build/ghidra-p4-1` ; mesure avant/après
- [ ] T005 [US1] `docs/16-sdk-libraries.md` (provenance, sha256, couverture par bibliothèque,
  non-correspondances et explications de version, impasses)

## Phase 4: User Story 2 — Layouts de classes (P2)

- [ ] T006 [US2] Trancher l'en-tête `TObject` (0x1C/0x20, `u16` en `+0x1E`) : constructeurs,
  dumps, preuve `mwshc` si possible
- [ ] T007 [US2] Écrire `tools/class_layouts.py` : champs depuis les écritures des
  constructeurs, les accès des méthodes et les dumps, pour au moins 10 classes (`TObject`,
  `TObjPlayer`, `TObjEnemy` et dérivés majeurs, `TItem*`, `TWindow*`…) →
  `symbols/class-fields.csv` + `symbols/types/classes.h` généré (`--check`), tailles égales aux
  allocations des fabriques
- [ ] T008 [US2] Intégration aux types (`ApplyTypes` : `this` typé pour toutes les méthodes des
  classes couvertes), test sur `build/ghidra-p4-2`, comptage des accès `this->` avant/après
- [ ] T009 [US2] `docs/17-class-layouts.md`

## Phase 5: User Story 3 — Arborescence de sources (P3)

- [X] T010 [US3] Écrire `tools/gen_sources.py` + `symbols/source-layout.csv` : `build/src/`
  (fichiers par classe, SDK par bibliothèque, runtime, modules), `include/`, `INDEX.md`,
  `index.csv` ; `--check` (placement unique, index complet, déterminisme)
- [X] T011 [US3] `docs/18-source-tree.md`

## Phase 6: User Story 4 — Points ouverts (P4)

- [ ] T012 [US4] Corriger le contrôle [3] de `check_types.py` (export non typé dédié ou
  analyse directe du binaire)
- [ ] T013 [US4] Expliquer les 102 fonctions disparues ; corriger les bornes (`8C033490` et les
  autres) via `symbols/function-bounds.csv` + `tools/ghidra/ApplyBounds.java` (pré-script) ;
  créer les initialiseurs statiques et les 9 cibles de vtable en échec
- [ ] T014 [US4] 61 vtables sans constructeur, 7 orphelines, `FUN_8c03f2c4` : traiter ou
  justifier
- [ ] T015 [US4] `docs/19-open-points.md` (tableau : point, origine, statut, preuve ou raison)

## Phase 7: Intégration et polish (agent principal)

- [ ] T016 Intégrer US4, puis US1, puis US2, puis US3 dans `tools/rebuild.sh` ; reconstruction
  et mesure après chaque intégration ; commit et push par chantier
- [ ] T017 Double reconstruction (SC-006) ; bilan SC-001 à SC-006 ; `README.md` et
  `docs/journal.md` ; push

## Dependencies & Execution Order

T001 → (US1 ∥ US2 ∥ US3 ∥ US4) → T016 → T017. US3 lit les noms et les types en l'état. Il sera
regénéré après l'intégration des autres.

## Parallel Example

```text
agent-p4-1 : T002 → T005   agent-p4-2 : T006 → T009
agent-p4-3 : T010 → T011   agent-p4-4 : T012 → T015
```
