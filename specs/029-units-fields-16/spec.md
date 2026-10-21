# Feature Specification: Phase 30 — unités, champs (quinzième lot)

**Feature Branch**: `029-units-fields-16`

**Created**: 2026-10-21

**Status**: Ready (phase 29 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 29)

- 18 606 signatures (93,0 %) ; 6 440 champs ; 2 446 globales (66,7 % des accès couverts) ;
- recompilation : 7 107 fonctions, 29,87 % des octets du jeu, 846 unités ; les trois dernières
  phases ajoutent 60 à 120 fonctions par chantier d'unités, arrêté tôt par économie : l'objectif
  est ramené à ce rythme ;
- impasse commune de [114] et [118] : adresse d'une globale chargée tôt dans un constructeur,
  registre différent de l'image.

## User Stories

1. **US1 — Unités (P1)** : unités partielles proches de la complétude ([118] : TObjHashiBase,
   TEffFreeze, TOMonitorMachine01, TObjRaderCol) ; une tentative bornée sur l'impasse commune.
2. **US2 — Champs (P1)** : +400 champs, méthode de [115].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 30,2 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 400 champs ; échantillon ≥ 18/20 ; `class_layouts --check` vert.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré hors de son chantier (leçon de la phase 29).
