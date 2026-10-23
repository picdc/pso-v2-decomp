# Feature Specification: Phase 43 — globales (douzième lot)

**Feature Branch**: `042-globals-12`

**Created**: 2026-10-23

**Status**: Ready (phase 42 close)

**Input**: enchaînement des phases ; consigne d'économie du 2026-10-22 : un seul sous-agent par
phase (alternance unités / globales), budget de 80 appels d'outils, Sonnet pour le travail
mécanique, index seul de [45], plus de lots de signatures.

## Contexte (fin de phase 42)

- 4 975 globales, 94,1 % des accès `DAT_` (2 651 jetons restants, 1 797 adresses) ;
- recompilation : 7 752 fonctions, 35,68 %, 906 unités ;
- globales signalées par [144] : 8C334B84 (table d'initialisation du frontal), 8C2EEE54.

## User Stories

1. **US1 — Globales (P1)** : 8C334B84 et 8C2EEE54, puis les `DAT_` les plus cités ; jamais
   d'adresse de `data-tables.csv`.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ +150 globales ; ≥ 95 % des accès `DAT_` ; `check_globals` et
  `data_tables --check` verts ; 0 décompilation en échec ; échantillon ≥ 18/20 ; budget tenu.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
