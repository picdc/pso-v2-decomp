# Feature Specification: Phase 16 — signatures, unités, reliquat du jeu, points ouverts

**Feature Branch**: `015-signatures-units-residue`

**Created**: 2026-10-19

**Status**: Ready (phase 15 close)

**Input**: « Passe à la prochaine phase lorsque celle-ci est terminée ».

## Contexte (fin de phase 15)

- 20 022 fonctions, 93,5 % nommées (91,5 % des octets) ; il reste environ 1 300 `FUN_`, dont
  environ 920 dans le code du jeu (8C010000–8C280000) et 380 dans la zone SDK et les îlots ;
- 9 237 signatures seulement (46,1 %) : c'est désormais l'indicateur le plus bas ;
- 4 491 fonctions recompilées, 12,04 % des octets du jeu, 455 unités ;
- 138 noms structurels, 38 vtables anonymes ; 20 fonctions à doubles branches FPSCR ;
  551 méthodes `(this, ...)` ;
- points ouverts relevés en phase 15 : bornes de 8C38631C et 8C3864CA (à l'intérieur de
  fonctions syFbr, vt8C386530 n'est pas une vtable), slot 28 `use` de `TObjAction`/`TItem`
  (changement de `slot_names()`), `TWindowDD`+0x8C (une règle NaN/dénormale doit exclure
  `f32`), globales `npc_b00_*`.

## User Stories

1. **US1 — Signatures (P1)** : prototypes des fonctions nommées sans signature, par le flux
   de données (paramètres lus, valeur rendue, types des appelants et des appelés), priorité aux
   méthodes des classes typées et aux fonctions appelées souvent.
2. **US2 — Unités (P2)** : nouvelles unités complètes (familles d'objets de décor, ennemis,
   fenêtres) avec les trois compilateurs ; relever les blocages restants.
3. **US3 — Reliquat du jeu (P3)** : les `FUN_` du jeu par lecture approfondie (appelants,
   données référencées, chaînes, voisinage dans l'unité), avec le niveau de confiance juste ;
   ce qui reste sans nom est classé par raison.
4. **US4 — Points ouverts et rendu (P4)** : les quatre points ci-dessus ; FPSCR et
   `(this, ...)` restants ; derniers `_vNN` et vtables anonymes.
5. **US5 — Flycast (conditionnelle)** : guide [66] prêt ; séance quand l'utilisateur est
   disponible.

## Success Criteria

- **SC-001** : ≥ 1 500 signatures nouvelles (> 53 %) ; échantillon ≥ 18/20 ; `check_types` vert.
- **SC-002** : ≥ 30 unités ; ≥ 13 % des octets recompilés.
- **SC-003** : ≥ 250 fonctions du jeu nommées ; `named_pct` ≥ 94,5 % ; reliquat classé.
- **SC-004** : 4/4 points ouverts tranchés ; `(this, ...)` < 400 ; ≥ 30 noms structurels
  remplacés.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes (provenance, point fixe indépendant de l'export et de
`../misc`, preuve prioritaire, échantillons, documentation française, docs/45, export recommité,
convention Ghidra par script versionné).
