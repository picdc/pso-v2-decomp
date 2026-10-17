# Feature Specification: Phase 11 — pointeurs typés, classes anonymes, slots restants, lecture

**Feature Branch**: `010-types-classes-reading`

**Created**: 2026-10-17

**Status**: Draft

**Input**: User description: « Une fois la phase 10 finie, enchaîne sur la phase 11 » — suite de
la phase 10.

## Contexte

Fin de phase 10 (chiffres exacts au bilan du journal et dans le tableau « Avancement » du
README) :
- 82 % des fonctions nommées, 14 500 avec un nom de rôle ; 4 371 noms par lecture ;
- **277 vtables sur 1 150 sans nom de classe** : leurs méthodes portent le préfixe `vt8C…`
  (164 noms de slots comptés comme structurels à cause de lui) ;
- **470 noms structurels `_vNN`** sur 225 slots (impasses listées dans docs/42) ;
- 7 200 signatures, mais une grande part des paramètres pointeurs restent `void *` : 488
  pointeurs du SDK faute de structures, les autres faute de type d'origine ([34]) ;
- 1 862 champs (la suite des champs est reportée à la phase 12) ;
- le destructeur 8C052284 porte le nom d'une autre classe (`THunterGuildSeqOnlineTask`) parce
  que `pso_gc_match.py` reprend `classes.csv` au lieu de `class-hierarchy.csv` ([43]) ;
- recompilation : 3 037 fonctions, 6,9 % des octets du jeu ; les unités restantes butent sur le
  blocage de l'ordre de `this` et l'attribution des registres r10–r14 ([45] §9, [40]).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Classes anonymes nommées (Priority: P1)

Un lecteur voit `TObjEneCanadine_on_hit` au lieu de `vt8C26E5CC_on_hit`. La classe d'une vtable
anonyme est nommée d'après le rôle établi de ses méthodes, de ses objets dans les dumps, et de
ses créateurs (fabriques, tables de création par zone).

**Independent Test**: vtables nommées ; aucune collision avec un nom de `classes.csv` ;
échantillon de 20 relu.

**Acceptance Scenarios**:

1. **Given** une vtable anonyme, **When** son rôle est établi par au moins deux indices
   indépendants, **Then** son nom est écrit dans un fichier d'entrée versionné lu par le
   générateur de hiérarchie, et toutes ses méthodes changent de préfixe au passage suivant.
2. **Given** un nom résiduel faux de `classes.csv` (cas 8C052284), **When** `class-hierarchy.csv`
   l'écarte, **Then** le générateur des noms de méthodes suit `class-hierarchy.csv`.

---

### User Story 2 - Lecteurs I et J (Priority: P2)

**Independent Test**: couverture ; deux échantillons de 20 relus.

---

### User Story 3 - Pointeurs typés (Priority: P3)

Les paramètres `void *` reçoivent leur type : structures du SDK reconstruites d'après leur
usage (sans en-tête téléchargé), et types d'origine propagés (objets locaux, champs, rappels).

**Independent Test**: nombre de paramètres pointeurs typés ; `check_types` à 0 ; échantillon
de 20 relu.

---

### User Story 4 - Slots restants et recompilation ciblée (Priority: P4)

Les impasses de docs/42 sont reprises (slots divergents nommés dans la classe intermédiaire
où le rôle se stabilise) ; les essais non versionnés du guide (P2.11, P6.9) et les tables de
`__sinit` deviennent des preuves ; nouvelles unités.

**Independent Test**: `_vNN` restants ; suite de preuves ; `match_units --check`.

---

### User Story 5 - Compilateur et SDK (Priority: P5)

L'utilisateur autorise (2026-10-17) le téléchargement d'autres versions de `mwshc`
(CodeWarrior for Dreamcast) et du Katana SDK, **hors dépôt**. Chaque build trouvé est essayé
sur les contre-épreuves du blocage de l'ordre de `this` ([45] §9) ; les en-têtes du SDK
(Ninja, Shinobi, Sofdec…) servent de référence aux types (US3).

**Independent Test**: inventaire des builds essayés et résultat sur §9 ; en-têtes disponibles
hors dépôt ; rien de propriétaire versionné.

### Edge Cases

- Deux vtables anonymes reçoivent le même nom candidat : suffixe distinctif ou pas de nom.
- Un type de pointeur déduit contredit une preuve à l'octet : la preuve prime.
- Une structure du SDK reconstruite n'est connue qu'en partie : champs inconnus en `pad`,
  taille seulement si elle est établie.

## Requirements *(mandatory)*

- **FR-001**: Résultats versionnés avec provenance, confiance et note d'indices.
- **FR-002**: Régénérable ; point fixe en au plus 3 passages, indépendant de l'export.
- **FR-003**: Une preuve à l'octet prime sur toute autre source.
- **FR-004**: Échantillons de 20 relus par l'agent principal.
- **FR-005**: Documentation en français, impasses comprises ; aucun binaire propriétaire versionné
  ni téléchargé sans accord (y compris les en-têtes du SDK).
- **FR-006**: Chaque sous-agent lit `docs/45-codegen-patterns.md` et y verse tout pattern
  nouveau avec sa preuve ou la mention « observé, non prouvé ».
- **FR-007**: Le tableau « Avancement » du README est régénéré par `tools/progress.py` à chaque
  reconstruction.

## Success Criteria *(mandatory)*

- **SC-001**: ≥ **100 vtables anonymes nommées** ; 8C052284 corrigé par le générateur ;
  échantillon ≥ 18/20.
- **SC-002**: ≥ **1 000 nouveaux noms** par lecture ; `named_pct` > **84 %** ; échantillons
  ≥ 18/20.
- **SC-003**: ≥ **400 paramètres pointeurs typés** de plus ; échantillon ≥ 18/20.
- **SC-004**: ≥ **150 noms `_vNN` remplacés** ; ≥ **20 nouvelles unités** de 2 fonctions ou plus ;
  P2.11 et P6.9 prouvés.
- **SC-005**: tout build de `mwshc` trouvé est essayé sur §9 (résultat documenté) ; les en-têtes
  du Katana SDK sont disponibles hors dépôt et cités par l'US3 ; aucun fichier propriétaire versionné.
- **SC-006**: point fixe en au plus 3 passages.

## Assumptions

- Phase 10 close et poussée ; conventions reconduites.
