---
description: "Tâches de la phase 3 — fonctions non virtuelles, globales, preuves, image vierge"
---

# Tasks: Phase 3 — fonctions non virtuelles, globales, preuves, image vierge

**Input**: `specs/002-functions-globals-proof/` (plan, spec, research, data-model, contracts, quickstart)

**Conventions** :
- formats : [contracts/files.md](contracts/files.md) ;
- documentation en français ;
- chaque sous-agent travaille sur sa propre copie `build/ghidra-p3-N` et ne commite pas ;
- l'agent principal intègre et commite des chemins explicites.

## Phase 1: Setup (agent principal)

- [X] T001 Créer les copies `build/ghidra-p3-{1,2,3,4}` depuis `build/ghidra` (état fin phase 2)
  et enregistrer la mesure de départ (`python3 tools/coverage.py phase3-start`)

## Phase 2: Foundational

Aucune tâche bloquante : la phase 2 a livré la fondation (mémoire, types, pipeline).

## Phase 3: User Story 1 — Fonctions non virtuelles nommées (P1) 🎯 MVP

**Independent Test** : `named_pct` > 45 après intégration ; `--sample 20 --seed 2026` ≥ 18/20.

- [ ] T002 [US1] Écrire `tools/name_functions.py` (déterministe) : sources R1 (chaînes de
  journal/debug, appelants de ctors et tables de création, données nommées, wrappers) →
  `symbols/function-names.csv` (`address,name,source,provenance,confidence,note`) ; options
  `--sample N --seed S`, `--stats`
- [ ] T003 [US1] Recouper les tables de création avec les identifiants d'ennemis et d'objets de
  newserv (`../pso-solo-enhancement/newserv/src/`, `notes/`) pour nommer les entrées par type
- [ ] T004 [US1] Écrire `tools/ghidra/ApplyFunctionNames.java` (règles 1 à 4), ou démontrer que
  `ApplyMethodNames.java` convient tel quel au nouveau CSV, et le tester sur `build/ghidra-p3-1`
- [ ] T005 [US1] Rédiger `docs/12-function-names.md` : règles par source, chiffres, échantillon
  relu (20 noms, graine 2026, verdict par nom), impasses

## Phase 4: User Story 2 — Variables globales typées (P2)

**Independent Test** : `python3 tools/check_globals.py` sort avec 0 ; ≥ 15 globales.

- [ ] T006 [P] [US2] Écrire `symbols/globals.csv` : globales connues (docs de
  `../pso-solo-enhancement`, `symbols/*labels*.txt`, newserv `.s`) et nouvelles (globales très
  référencées dont le type se déduit des accès), avec les types de `symbols/types/*.h`
- [ ] T007 [US2] Écrire `tools/check_globals.py` (compatibilité valeur/type dans les 23 dumps)
  et `tools/ghidra/ApplyGlobals.java` (label + type de donnée), testé sur `build/ghidra-p3-2`,
  avec un exemple de C avant/après
- [ ] T008 [US2] Rédiger `docs/13-globals.md`

## Phase 5: User Story 3 — Preuves par recompilation (P3)

**Independent Test** : `tools/run_proofs.sh` sort avec 0 ; ≥ 10 fonctions, ≥ 3 types
d'hypothèses, ≥ 1 contre-épreuve.

- [ ] T009 [P] [US3] Écrire `tools/run_proofs.sh` (rejoue `tests/mwshc/*`, gère
  `@expect-fail`, résumé) et ajouter les annotations `@hypothesis`/`@confirms` à
  `tests/mwshc/item_count.cpp`
- [ ] T010 [US3] Ajouter des preuves (`tests/mwshc/*.cpp`) : accesseurs/feuilles de
  `TItem`/`TObjPlayer`/`TObject` (`run_tasks`…), handlers 6x simples typés par la phase 2
  (signature), runtime (`__ptmf_test`, divisions), signé/non signé, au moins une contre-épreuve
- [ ] T011 [US3] Produire `symbols/proofs.csv` (`address,symbol_file,item,hypothesis,proof_file`)
  qui liste les entrées confirmées
- [ ] T012 [US3] Rédiger `docs/14-proofs.md` (recettes CodeWarrior observées, échecs)

## Phase 6: User Story 4 — Image vierge depuis le disque (P4)

**Independent Test** : `symbols/image-sources.md` présente une image décodée avec 100 % des
différences classées, ou une impossibilité argumentée.

- [ ] T013 [P] [US4] Étudier le décodeur de newserv (`src/DCSerialNumbers.cc`,
  `decrypt-dcv2-executable`), les fichiers des pistes (`../pso-solo-enhancement/cdi-work/`,
  `tdata01.iso`, `tdata02.iso`, `stage2-disc/`) et la documentation du projet PAL (lecture
  seule ; ne pas réutiliser son code) ; identifier les fichiers à décoder
- [ ] T014 [US4] Écrire `tools/decode_disc_image.sh|py` (sorties dans `build/disc/`) et
  produire l'image ; la comparer à `build/baserom.bin` et classer les différences dans
  `symbols/image-sources.md`
- [ ] T015 [US4] Rédiger `docs/15-disc-image.md` (méthode, résultat, impasses)

## Phase 7: Intégration et polish (agent principal)

- [ ] T016 Intégrer US2 (globales) : `rebuild.sh`, reconstruction, mesure, commit
- [ ] T017 Intégrer US1 (noms de fonctions) : `rebuild.sh`, reconstruction, mesure, commit
- [ ] T018 Intégrer US3 : `tools/run_proofs.sh` dans `rebuild.sh` (étape optionnelle si
  `mwshc` est absent), mises à jour de confiance, commit
- [ ] T019 Intégrer US4 : option `IMAGE_SOURCE=disc|dump` dans `rebuild.sh` si l'image est
  validée, commit
- [ ] T020 Double reconstruction (SC-007) ; bilan SC-001 à SC-007 dans `docs/journal.md` et
  `README.md` ; commit

## Dependencies & Execution Order

- T001 → (US1 ∥ US2 ∥ US3 ∥ US4) → T016 → T017 → T018 → T019 → T020.
- US1 peut tirer parti des globales d'US2, mais ne doit pas en dépendre. On réitère à
  l'intégration si besoin.

## Parallel Example

```text
agent-p3-1 : T002 → T005   (build/ghidra-p3-1)
agent-p3-2 : T006 → T008   (build/ghidra-p3-2)
agent-p3-3 : T009 → T012   (mwshc + baserom ; build/ghidra-p3-3 si besoin)
agent-p3-4 : T013 → T015   (newserv, cdi-work)
```

## Implementation Strategy

MVP = US1 (critère chiffré non atteint en phase 2). Les autres chantiers sont livrés et
intégrés indépendamment.
