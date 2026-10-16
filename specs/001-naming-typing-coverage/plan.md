# Implementation Plan: Phase 2 — couverture de nommage et de typage

**Branch**: `001-naming-typing-coverage` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-naming-typing-coverage/spec.md`

## Summary

Faire passer la couverture de nommage de 36,8 % à au moins 45 %, et donner des noms et des types
sémantiques au code de PSO v2 DC. Le travail se fait en quatre chantiers parallèles, confiés à
des sous-agents :
1. hiérarchie de classes et nommage des vtables ;
2. noms sémantiques depuis pso-gc ;
3. identification du compilateur ;
4. types et signatures depuis newserv.

La recherche (R1) a fait apparaître un prérequis transverse : une **étape de fondation** menée
par l'agent principal. Elle découpe la mémoire en blocs avec permissions et fixe l'état FPU, pour
que le décompilateur résolve les constantes et supprime le bruit `FPSCR_SZ`.

## Technical Context

**Language/Version**: Python 3.14 (+ numpy) pour l'analyse directe de l'image ; Java 21 pour les
scripts Ghidra 12.1.2 headless

**Primary Dependencies**: Ghidra 12.1.2 (`analyzeHeadless`, décompilateur, parseur C),
dc-re-ghidra, pso-gc (référence), newserv `src/CommandFormats.hh` et `notes/` (référence) ;
binutils SH et gdb-multiarch en option (en cours d'installation)

**Storage**: fichiers texte versionnés (`symbols/*.csv`, `symbols/types/*.h`) ; artefacts dérivés
dans `build/` (gitignored)

**Testing**: scripts de validation Python (`--validate`, `check_*.py`) qui confrontent les
résultats à la phase 1, aux dumps et aux tailles newserv ; déterminisme vérifié par double
exécution

**Target Platform**: Linux (poste de l'utilisateur), 20 cœurs, 62 Go de RAM

**Project Type**: pipeline d'analyse / outillage de reverse engineering (CLI)

**Performance Goals**: pipeline complet ≤ 45 min ; chaque script Python ≤ 2 min

**Constraints**: un seul écrivain par projet Ghidra ; aucune donnée propriétaire versionnée ;
documentation en français

**Scale/Scope**: 16 298 fonctions, 1 150 vtables, 1 090 chaînes de classes, ~200 handlers
réseau, 388 opcodes de quête

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Application dans ce plan | Statut |
|---|---|---|
| I. Reproductibilité | Chaque chantier livre un script intégré à `tools/rebuild.sh`. Aucune modification manuelle du projet Ghidra. Résultats dans `symbols/` | ✅ |
| II. Traçabilité | Colonnes `provenance`/`confidence` obligatoires ([contrat](contracts/symbol-files.md)). Noms structurels distingués des noms sémantiques dans la mesure | ✅ |
| III. Vérification empirique | Validation croisée sur la phase 1 (SC-003), garde-fou des dumps pour la carte mémoire, tailles newserv vérifiées | ✅ |
| IV. Noms établis | Règle 1 du contrat : `USER_DEFINED`/`IMPORTED` jamais renommés. Remplacement d'un nom `ANALYSIS` sous condition de confiance | ✅ |
| V. Documentation | Un document numéroté par chantier (`docs/05` à `docs/08`) + journal | ✅ |
| VI. Commits | Un commit par tâche cohérente, avec effet mesuré | ✅ |
| Contrainte « un écrivain Ghidra » | Copies `build/ghidra-<chantier>` en lecture seule pour les sous-agents ; intégration séquentielle par l'agent principal | ✅ |

Re-check post-design : conforme, aucune violation à justifier.

## Project Structure

### Documentation (this feature)

```text
specs/001-naming-typing-coverage/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/symbol-files.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/
├── rebuild.sh                     # + étapes fondation et chantiers 1, 2, 4
├── coverage.py                    # NOUVEAU — mesure de couverture (FR-009)
├── memory_map.py                  # NOUVEAU (fondation) — génère/vérifie symbols/memory-map.csv
├── class_hierarchy.py             # NOUVEAU (chantier 1)
├── pso_gc_match.py                # NOUVEAU (chantier 2)
├── compiler_fingerprint.py        # NOUVEAU (chantier 3)
├── check_types.py                 # NOUVEAU (chantier 4)
└── ghidra/
    ├── decomp.sh                  # NOUVEAU — décompile des adresses (projet paramétrable)
    ├── SetupMemory.java           # NOUVEAU (fondation) — blocs + FPSCR, en pré-analyse
    ├── ApplyHierarchy.java        # NOUVEAU (chantier 1)
    ├── ApplyMethodNames.java      # NOUVEAU (chantier 2)
    └── ApplyTypes.java            # NOUVEAU (chantier 4)
symbols/
├── memory-map.csv                 # fondation
├── class-hierarchy.csv            # chantier 1
├── method-names.csv               # chantier 2
├── types/*.h, signatures.csv      # chantier 4
docs/
├── 05-class-hierarchy.md          # chantier 1
├── 06-semantic-names.md           # chantier 2
├── 07-compiler.md                 # chantier 3
├── 08-types.md                    # chantier 4
└── journal.md
```

**Structure Decision** : on garde la structure de la phase 1 (`tools/`, `tools/ghidra/`,
`symbols/`, `docs/`). Chaque chantier possède des fichiers **disjoints**, condition du
parallélisme sans conflit. Seuls `tools/rebuild.sh` et `docs/journal.md` sont partagés : ils sont
modifiés par l'agent principal à l'intégration.

## Orchestration

1. **Fondation** (agent principal, séquentiel) : carte mémoire + FPSCR, reconstruction du
   projet, nouvel export, mesure de référence, commit.
2. **Chantiers 1 à 4** (4 sous-agents en parallèle) : chacun copie `build/ghidra` vers
   `build/ghidra-cN`, travaille en lecture seule, livre scripts, symboles et documentation,
   **sans commiter** (l'agent principal commite pour garder des commits atomiques et ordonnés).
3. **Intégration** (agent principal) : relecture, branchement dans `rebuild.sh`, ordre
   d'application (hiérarchie → noms pso-gc → types), reconstruction, mesure, un commit par
   chantier.
4. **Itération** : le chantier 2 relance la propagation des noms une fois la hiérarchie du
   chantier 1 intégrée.

## Complexity Tracking

Aucune violation de la constitution à justifier.
