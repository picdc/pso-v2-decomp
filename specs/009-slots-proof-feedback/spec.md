# Feature Specification: Phase 10 — rôles des slots virtuels, retour des preuves, lecture

**Feature Branch**: `009-slots-proof-feedback`

**Created**: 2026-10-17

**Status**: Draft

**Input**: User description: « Une fois terminé passe à la phase 10 automatiquement » — suite de
la phase 9.

## Contexte

Fin de phase 9 (chiffres exacts au bilan du journal) :
- environ 75 % des fonctions nommées, dont 3 352 par lecture et 390 SDK par analyse ;
- **1 684 noms structurels `Classe_vNN`** : la méthode est située dans sa vtable, mais son rôle
  est inconnu. Ils se concentrent sur quelques bases : `vt8C26D23C` (base joueurs et ennemis),
  `vt8C26E5CC` (base des armes), `TItem`, `TObjPlayer`… Nommer le **slot** une fois, dans la
  classe qui le définit, nommerait toutes ses redéfinitions ;
- les sources recompilées à l'octet ont accumulé des **contradictions** avec les symboles
  existants, listées dans `docs/24`, `28`, `31` et `36` : arités et types de paramètres, bornes
  de fonctions manquantes, types de globales (`game_mode`), racines de classes à vptr décalé,
  noms d'analyse trompeurs. Elles ne sont pas encore reportées dans les générateurs ;
- 1 429 champs ; 2 882 fonctions recompilées (221 unités, 6,30 % des octets, 5,13 % hors
  familles générées).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recompilation, suite (Priority: P1)

**Independent Test**: suite de preuves ; `match_units` ; octets avec et sans familles.

---

### User Story 2 - Lecteurs G et H (Priority: P2)

Un lecteur voit 1 000 noms de rôle de plus.

**Independent Test**: couverture ; deux échantillons de 20 relus.

---

### User Story 3 - Rôles des slots virtuels (Priority: P3)

Un lecteur voit `TObjEneSlime_take_damage` au lieu de `TObjEneSlime_v52`. Le rôle est établi
une fois pour le slot de la classe de base, puis donné à toutes les redéfinitions.

**Independent Test**: slots nommés ; noms structurels remplacés ; échantillon de 20 slots relu
sur plusieurs redéfinitions chacun.

**Acceptance Scenarios**:

1. **Given** un slot d'une base, **When** son rôle est établi (appelants qui l'invoquent par la
   vtable, redéfinitions concordantes), **Then** il est écrit une fois et propagé par le
   générateur des noms de méthodes, sans écraser un nom pso-gc ou `certain`.
2. **Given** des redéfinitions de rôles divergents, **When** le slot est examiné, **Then** il
   n'est pas nommé.

---

### User Story 4 - Retour des preuves dans les symboles (Priority: P4)

Les contradictions trouvées par la recompilation à l'identique sont reportées dans les
générateurs : chaque fait prouvé à l'octet corrige le symbole correspondant.

Contradictions déjà connues à inclure : la règle de [30] §1 (« un `exts.w` dans l'appelé
désigne un paramètre `int` ») est contredite par [45] P2.4 (un paramètre `short` est étendu
par l'appelé lui-même, preuve `units/TSwitch.cpp` en 8C03D33C) ; la règle correspondante de
`tools/signatures/` doit être revue. [14] sur le déplacement des appels virtuels est corrigé
par [45] P4.13.

**Independent Test**: chaque contradiction listée a un statut (corrigée dans un générateur, ou
écartée avec raison) ; les contrôles restent à 0.

---

### User Story 5 - Champs, suite (Priority: P5)

**Independent Test**: `class_layouts --check` à 0 ; indépendance vis-à-vis de l'export ;
échantillon relu.

### Edge Cases

- Un slot nommé contredit un nom pso-gc d'une redéfinition : le nom pso-gc prime pour cette
  fonction, et le conflit est consigné.
- Une contradiction issue d'une preuve vise un fichier saisi à la main : la correction passe
  par un fichier d'entrée versionné (surcharge documentée), pas par une édition de sortie.

## Requirements *(mandatory)*

- **FR-001**: Résultats versionnés avec provenance, confiance et note d'indices.
- **FR-002**: Régénérable ; point fixe en au plus 3 passages, indépendant de l'export.
- **FR-003**: Une preuve à l'octet prime sur toute autre source.
- **FR-004**: Échantillons de 20 relus par l'agent principal.
- **FR-005**: Documentation en français, impasses comprises ; aucun binaire propriétaire versionné
  ni téléchargé sans accord.
- **FR-006**: Le guide des patterns du compilateur (`docs/45-codegen-patterns.md`) est lu par
  chaque sous-agent. Tout pattern nouveau (désassemblage ↔ idiome source) y est ajouté avec sa
  preuve ou la mention « observé, non prouvé » (demande de l'utilisateur : servir aux autres
  décompilations Dreamcast et aux agents).

## Success Criteria *(mandatory)*

- **SC-001**: ≥ **50 nouvelles unités** de 2 fonctions ou plus ; ≥ **250 fonctions écrites à
  la main** ; part des octets hors familles générées > **6 %**.
- **SC-002**: ≥ **1 000 nouveaux noms** par lecture ; `named_pct` > **78 %** ; échantillons
  ≥ 18/20.
- **SC-003**: ≥ **120 slots nommés**, et ≥ **800 noms structurels `_vNN`** remplacés ;
  échantillon ≥ 18/20.
- **SC-004**: **toutes les contradictions** des docs 24, 28, 31 et 36 ont un statut ; ≥ 80 %
  sont corrigées dans un générateur.
- **SC-005**: ≥ **400 nouveaux champs** ; échantillon ≥ 18/20.
- **SC-006**: point fixe en au plus 3 passages.

## Assumptions

- Phase 9 close et poussée ; conventions reconduites.
