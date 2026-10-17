# Implementation Plan: Phase 10 — rôles des slots virtuels, retour des preuves, lecture

**Branch**: `009-slots-proof-feedback` | **Date**: 2026-10-17 | **Spec**: [spec.md](spec.md)

## Summary

Six sous-agents : unités (US1), lecteurs G et H (US2), slots virtuels (US3), retour des preuves
(US4), champs (US5). Décisions : [research.md](research.md) ; fichiers :
[contracts/files.md](contracts/files.md).

## Technical Context

Python 3.14, Java 21 / Ghidra 12.1.2, `mwshc` 2.4 hors dépôt ; copies `build/ghidra-p10-1..6`.

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Nouveaux fichiers d'entrée lus par les générateurs ; point fixe | ✅ |
| II. Traçabilité | Provenances `slot-analysis`, `proof` ; notes d'indices | ✅ |
| III. Vérification empirique | Les preuves corrigent les symboles ; échantillons relus | ✅ |
| IV. Noms établis | pso-gc et `certain` jamais écrasés | ✅ |
| V. Documentation | docs 40 à 44 | ✅ |
| VI. Commits | Un par chantier intégré, push | ✅ |

## Orchestration

Phase 9 close → six sous-agents → intégration (preuves → slots → champs → noms → unités) →
relectures → point fixe → bilan.

## Complexity Tracking

Aucune violation.
