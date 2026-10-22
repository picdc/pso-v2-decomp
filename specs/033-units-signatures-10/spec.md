# Feature Specification: Phase 34 — unités, signatures (dixième lot)

**Feature Branch**: `033-units-signatures-10`

**Created**: 2026-10-22

**Status**: Ready (phase 33 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 33)

- 18 888 signatures (94,4 %) ; 6 679 champs (réservoir épuisé) ; 3 591 globales (83,0 %) ;
- recompilation : 7 266 fonctions, 32,00 % des octets du jeu, 865 unités ; 27 unités partielles
  à une seule fonction près ([126] §5) ; `TTecCtrl` 8/11, `TTecLuker` 22/23.

## User Stories

1. **US1 — Unités (P1)** : compléter des unités partielles à une fonction près (en écartant
   l'impasse des registres de constructeur), puis `TTecCtrl`.
2. **US2 — Signatures (P1)** : +200 signatures ; fonctions encore non signées du jeu d'abord.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 32,5 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 19 090 signatures ; accord avec les preuves ≥ 95 % ; 0 décompilation en échec ;
  échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré hors de son chantier.
