# Feature Specification: Phase 41 — unités, signatures (treizième lot)

**Feature Branch**: `040-units-signatures-13`

**Created**: 2026-10-22

**Status**: Ready (phase 40 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 40)

- 19 295 signatures (96,4 %) ; 4 679 globales (92,7 %) ; 6 679 champs (réservoir épuisé) ;
- recompilation : 7 602 fonctions, 34,77 %, 899 unités ([140]) ; partielles
  `str_can_t_create_ADXT_BGM_d` (13/14), `TObjPlayerEnding` (constructeur) ;
- levier principal des signatures ([141]) : ~15 fonctions à structure de 8 octets par valeur
  (`receive_attack` de 7 classes, `player_add_status_effect`, `TProtocol_send_chat`,
  `TProtocol_send_find_user`) ; il faut des types `Attack`, `PlayerTag`, `ChatOptions` ;
  5 `void` d'analysis suspects (chemin r0 écrit + chemin de déchet).

## User Stories

1. **US1 — Unités (P1)** : classes jamais tentées, les plus petites d'abord.
2. **US2 — Signatures (P1)** : +100 ; structures de 8 octets par valeur avec les types ajoutés à
   la main dans `symbols/types/base.h` (taille vérifiée par `check_types`) ; `void` suspects.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 35,1 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 19 395 signatures ; accord avec les preuves ≥ 95 % ; `check_types` et
  `gen_types --check` verts ; 0 décompilation en échec ; échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
