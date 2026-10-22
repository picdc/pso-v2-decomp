# Feature Specification: Phase 36 — unités, résidu de nommage (troisième lot)

**Feature Branch**: `035-units-naming-residue-3`

**Created**: 2026-10-22

**Status**: Ready (phase 35 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 35)

- 19 881 fonctions nommées sur 20 009 (99,4 %) : 121 `FUN_` restent dans l'export, 43 noms
  structurels, 10 vtables sans nom (1 137/1 147) ; dernier lot de résidu en phase 21 ([88]) ;
- 19 127 signatures (95,6 %) ; 4 041 globales (87,6 %) ; 6 679 champs (réservoir épuisé) ;
- recompilation : 7 354 fonctions, 32,69 % des octets du jeu, 871 unités. La recherche d'un autre
  build du compilateur est épuisée ([50]) : l'impasse des registres n'a pas d'autre levier.

## User Stories

1. **US1 — Unités (P1)** : unités jamais tentées et partielles à une fonction près (hors impasse
   des registres).
2. **US2 — Résidu de nommage (P1)** : nommer par le code les `FUN_` restants, les noms
   structurels, les vtables sans nom ; documenter chaque impasse.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 33,2 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 80 des 121 `FUN_` nommés ; ≥ 3 vtables nommées ; échantillon ≥ 18/20 ;
  0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
