# Implementation Plan: Phase 8 — lecture à grande échelle, unités et types de pointeurs

**Branch**: `007-reading-at-scale` | **Date**: 2026-10-16 | **Spec**: [spec.md](spec.md)

## Summary

Six chantiers parallèles : unités (US1), lecteurs C et D (US2), champs (US3), pointeurs typés
(US4), globales (US5). Décisions : [research.md](research.md) ; fichiers :
[contracts/files.md](contracts/files.md).

## Technical Context

Python 3.14, Java 21 / Ghidra 12.1.2, `mwshc` 2.4 hors dépôt ; outils des phases 1 à 7 ; un
écrivain par projet Ghidra (`build/ghidra-p8-1..6`) ; pipeline ≤ 40 min par passage.

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Outils versionnés et branchés ; point fixe indépendant de l'export | ✅ |
| II. Traçabilité | Provenance, confiance, note d'indices | ✅ |
| III. Vérification empirique | Recompilation, dumps, échantillons relus par l'agent principal | ✅ |
| IV. Noms établis | Pas d'écrasement d'une confiance supérieure | ✅ |
| V. Documentation | docs 31 à 35 | ✅ |
| VI. Commits | Un par chantier intégré, push | ✅ |

## Orchestration

1. Phase 7 close ; copies Ghidra ; six sous-agents.
2. Intégration : globales → champs → pointeurs typés → noms → unités ; relectures ; point fixe ;
   bilan.

## Complexity Tracking

Aucune violation.
