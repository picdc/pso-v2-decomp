# Feature Specification: Phase 8 — lecture à grande échelle, unités et types de pointeurs

**Feature Branch**: `007-reading-at-scale`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: « Une fois que c'est terminé continue sur ta lancée et passe à la
phase suivante » — suite de la phase 7, chantiers choisis d'après son bilan.

## Contexte

Fin de phase 7 :
- 19 334 fonctions, environ 66 % nommées ; 6 450 encore anonymes (2 445 sous 8C150000, 4 013
  au-dessus) ;
- 1 223 fonctions recompilées à l'identique (489 à la main), 76 unités complètes déclarées,
  3,2 % des octets du jeu ; un blocage connu : l'ordre de chargement de `this` avant un appel ;
- 4 631 signatures, mais 1 369 paramètres restent `void *` faute de type établi ;
- 559 champs nommés sur 6 718 (6 147 `f_XXXX`) ; 186 globales.

Les sources automatiques sont épuisées : le progrès passe par la **lecture** (noms, champs,
globales), la **recompilation** (unités) et le **typage des pointeurs** à partir des noms et
layouts désormais disponibles.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Unités recompilées, suite (Priority: P1)

Un contributeur dispose de 75 unités complètes de plus (objets de carte, ennemis simples,
fenêtres), et d'une analyse du blocage « ordre de `this` ».

**Independent Test**: suite de preuves conforme ; `match_units` ; part des octets.

**Acceptance Scenarios**:

1. **Given** une unité choisie, **When** elle est déclarée complète, **Then** chaque fonction
   correspond à l'octet.
2. **Given** le blocage de l'ordre de `this`, **When** il est étudié, **Then** l'hypothèse
   (idiome source, option du compilateur, version) est testée et documentée.

---

### User Story 2 - Noms par lecture, troisième et quatrième lecteurs (Priority: P2)

Un lecteur voit un nom de rôle pour 1 000 fonctions anonymes de plus.

**Independent Test**: couverture ; échantillon de 20 par lecteur relu par l'agent principal
(≥ 18/20).

---

### User Story 3 - Rôles des champs, suite (Priority: P3)

Un lecteur voit les champs les plus accédés des classes du jeu nommés par leur rôle.

**Independent Test**: champs nommés ; `class_layouts --check` à 0 ; échantillon ≥ 18/20.

---

### User Story 4 - Pointeurs typés (Priority: P4)

Un lecteur voit `TObjPlayer *player` au lieu de `void *arg2` dans les prototypes, quand la classe
ou la structure pointée est établie (accès, appelés typés, valeurs passées).

**Independent Test**: nombre de `void *` remplacés ; `check_types` à 0 ; aucune contradiction
avec les preuves ; échantillon ≥ 18/20.

---

### User Story 5 - Globales, suite (Priority: P5)

Un lecteur voit 120 globales de plus nommées et typées, contrôlées sur les dumps.

**Independent Test**: `check_globals` à 0 ; échantillon ≥ 18/20.

### Edge Cases

- Un pointeur typé contredit l'accès d'un appelant : le type est retiré.
- Un nom de champ ou de fonction lu entre en conflit avec un autre chantier : l'agent principal
  tranche à la fusion, la plus haute confiance l'emporte.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Résultats versionnés avec provenance, confiance et note d'indices.
- **FR-002**: Tout résultat calculé est régénérable par un outil versionné branché dans le
  pipeline ; point fixe en au plus 3 passages, indépendant des noms déjà visibles dans l'export.
- **FR-003**: Pas d'écrasement d'une confiance supérieure ; une preuve prime.
- **FR-004**: Échantillon de 20 relu par l'agent principal pour chaque chantier de lecture ou de
  typage.
- **FR-005**: Mesures avant/après ; documentation en français, impasses comprises.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: ≥ **75 nouvelles unités complètes** déclarées ; part des octets du jeu > **5 %** ;
  blocage de l'ordre de `this` analysé.
- **SC-002**: ≥ **1 000 nouveaux noms** par lecture ; `named_pct` > **70 %** ; deux
  échantillons ≥ 18/20.
- **SC-003**: ≥ **300 nouveaux champs** nommés (≥ 850 au total) ; échantillon ≥ 18/20.
- **SC-004**: ≥ **400 paramètres `void *`** remplacés par un pointeur typé ; `check_types` à 0 ;
  échantillon ≥ 18/20.
- **SC-005**: ≥ **120 nouvelles globales** (≥ 306) ; `check_globals` à 0 ; échantillon ≥ 18/20.
- **SC-006**: point fixe en au plus 3 passages.

## Assumptions

- Phase 7 close et poussée ; conventions reconduites (copies Ghidra par sous-agent, sous-agents
  sans commit, lecteurs écrivant dans `build/`, intégration et relecture par l'agent principal).
