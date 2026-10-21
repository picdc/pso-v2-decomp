# Feature Specification: Phase 32 — unités, signatures (neuvième lot)

**Feature Branch**: `031-units-signatures-9`

**Created**: 2026-10-21

**Status**: Ready (phase 31 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 31)

- 18 609 signatures (93,0 %) ; 6 679 champs (réservoir épuisé) ; 2 749 globales (76,2 %) ;
- recompilation : 7 199 fonctions, 30,89 % des octets du jeu, 858 unités ; pistes de [122] :
  `TTecRaBarta`, `TTecMegid`, `TTecBarta`, `TTecGiBarta` (forme de `TTecFoie`), `TTecZonde`,
  `TTecGiZonde` ;
- impasses de [119] : règles sous 95 % (r4 fixé à tous les sites, souches du SDK, retours
  indéterminés du code SHC, chemins mêlés) ; 68 adresses dont la preuve `def` est plus courte
  que la `decl` d'un appelant prouvé.

## User Stories

1. **US1 — Unités (P1)** : famille `TTec*` puis unités jamais tentées.
2. **US2 — Signatures (P1)** : +250 signatures ; affiner les règles sous le seuil de [119] pour
   les rendre sûres (≥ 95 %) sur un sous-ensemble.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 31,4 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 18 860 signatures ; accord avec les preuves ≥ 95 % ; 0 décompilation en échec ;
  échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré hors de son chantier (US2 : ne pas versionner un
`function-names.csv` régénéré).
