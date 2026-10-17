# Implementation Plan: Phase 12 — unités par compilateur, champs, classes et slots, retour des preuves

**Branch**: `011-units-fields-feedback` | **Date**: 2026-10-18 | **Spec**: [spec.md](spec.md)

## Summary

Six sous-agents : unités (US1), lecteurs K et L (US2), champs (US3), classes et slots (US4),
retour des preuves et SDK récent (US5). Fichiers : [contracts/files.md](contracts/files.md).

## Technical Context

Python 3.14, Java 21 / Ghidra 12.1.2 ; compilateurs hors dépôt : `mwshc` mars et mai, plug-in
IDE R3 de juin via `tools/cw_plugin_host` ; copies `build/ghidra-p12-1..5`.

## Constitution Check

| Principe | Application | Statut |
|---|---|---|
| I. Reproductibilité | Entrées versionnées ; reconstruction identique sans `../misc` | ✅ |
| II. Traçabilité | Provenances et notes ; `@compiler` par fichier | ✅ |
| III. Vérification empirique | Preuves à l'octet ; échantillons relus | ✅ |
| IV. Noms établis | pso-gc et `certain` jamais écrasés | ✅ |
| V. Documentation | docs 52 à 56 ; guide 45 enrichi | ✅ |
| VI. Commits | Un par chantier intégré, push | ✅ |

## Orchestration

Phase 11 close → six sous-agents → intégration (preuves → classes/slots → champs → noms →
unités) → relectures → point fixe → bilan.

## Complexity Tracking

Aucune violation.
