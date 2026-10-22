# Feature Specification: Phase 40 — unités, signatures (douzième lot)

**Feature Branch**: `039-units-signatures-12`

**Created**: 2026-10-22

**Status**: Ready (phase 39 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 39)

- 19 217 signatures (96,0 %) ; 4 679 globales (92,7 %) ; 6 679 champs (réservoir épuisé) ;
- recompilation : 7 546 fonctions, 34,31 %, 895 unités ([138]) ; partielles `TObjPlayerEnding`,
  `TQuestListOnline` ;
- signatures à reporter de [138] : 8C01D020 (flottant en 3e position), 8C1A7AB8 (rend `short *`),
  `TObjDFEnding_draw_player` ; pistes de [137] : 51 fonctions à structure passée par valeur,
  en-têtes Katana bloqués par une sauvegarde de contexte.

## User Stories

1. **US1 — Unités (P1)** : fin de `TQuestListOnline`, puis classes jamais tentées.
2. **US2 — Signatures (P1)** : +100 signatures, dont les reports de [138] ; pistes de [137].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 34,7 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 19 317 signatures ; accord avec les preuves ≥ 95 % ; 0 décompilation en échec ;
  échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
