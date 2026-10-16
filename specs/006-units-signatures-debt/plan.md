# Implementation Plan: Phase 7 — unités recompilées, noms et signatures par analyse, dette

**Branch**: `006-units-signatures-debt` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

## Summary

Cinq chantiers parallèles : (1) unités de traduction recompilées en entier ; (2) et (3) deux
lecteurs nomment 800 fonctions de plus, chacun sur une moitié de l'espace du jeu ; (4) 500
signatures par analyse ; (5) les neuf points ouverts de la phase 6.

Décisions : [research.md](research.md). Formats : [contracts/files.md](contracts/files.md).

## Technical Context

**Language/Version**: Python 3.14 ; Java 21 (Ghidra 12.1.2) ; C/C++ via `mwshc` 2.4 (hors dépôt)

**Primary Dependencies**: outils des phases 1 à 6 ; export `build/decomp` ; 23 dumps ; newserv

**Storage**: `symbols/`, `tests/` versionnés ; `build/` dérivé

**Testing**: suite de preuves, `match_units`, `check_types`, `class_layouts --check`,
`check_globals`, échantillons relus par l'agent principal, point fixe

**Target Platform**: Linux — **Project Type**: pipeline d'analyse (CLI)

**Performance Goals**: pipeline ≤ 35 min par passage

**Constraints**: un écrivain par projet Ghidra ; aucun binaire propriétaire versionné ;
documentation en français ; une source de vérité par sortie générée

**Scale/Scope**: 7 300 fonctions anonymes ; 945 unités ; 592 signatures

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Plus d'étape manuelle (`gen_types` régénéré) ; point fixe vérifié | ✅ |
| II. Traçabilité | Provenance `analysis` et notes d'indices ; preuves avec hypothèses | ✅ |
| III. Vérification empirique | Recompilation à l'octet ; échantillons relus par un autre agent | ✅ |
| IV. Noms établis | Pas d'écrasement d'une confiance supérieure | ✅ |
| V. Documentation | `docs/28-units.md`, `29-analysis-names-2.md`, `30-signatures.md`, `19-open-points.md` (section phase 7) | ✅ |
| VI. Commits | Un par chantier intégré, chemins explicites, push | ✅ |

## Project Structure

```text
US1  tests/mwshc/ (dont units/), tools/mw_compare.py, run_proofs.sh, match_candidates.py,
     match_units.py, coverage.py, symbols/proofs.csv, docs/28-units.md
US2  build/p7-us2/names.csv, build/p7-us2/notes.md        (lecteur A, < 8C150000)
US3  build/p7-us3/names.csv, build/p7-us3/notes.md        (lecteur B, ≥ 8C150000)
US4  symbols/analysis-signatures.csv, tools/gen_types.py, symbols/signatures.csv, docs/30-signatures.md
US5  tools/class_hierarchy.py, name_functions.py, function_bounds.py, pso_gc_match.py,
     symbols/globals.csv (renommage), source-layout.csv, function-bounds.csv, tools/rebuild.sh,
     tools/check_globals.py, docs/19-open-points.md
```

`docs/29-analysis-names-2.md` est écrit par l'agent principal à partir des notes des deux
lecteurs.

## Orchestration

1. Phase 6 close ; copies `build/ghidra-p7-{1..5}`.
2. Cinq sous-agents en parallèle.
3. Intégration : dette → signatures → noms (fusion des deux lots) → unités ; relectures ;
   passages jusqu'au point fixe ; bilan.

## Complexity Tracking

Aucune violation.
