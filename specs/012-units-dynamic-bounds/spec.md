# Feature Specification: Phase 13 — unités, bornes par pointeurs de données, analyse dynamique, lecture

**Feature Branch**: `012-units-dynamic-bounds`

**Created**: 2026-10-18

**Status**: Draft (préparée pendant la phase 12, chiffres à confirmer au bilan de la phase 12)

**Input**: User description: « s'il reste de l'utilisation prépare la phase 13 ».

## Contexte (fin de phase 12, à confirmer)

- environ 88 % des fonctions nommées ; 6 414 noms par lecture ;
- 1 044 vtables nommées sur 1 150 ; environ 160 `_vNN` ;
- 2 331 champs nommés ;
- **424 cibles de pointeurs de données** qui ne sont pas des débuts de fonction, dont 410 suivent
  une fin de fonction (`build/p12-us5/data-pointer-starts.csv`, [56]) : candidates à des débuts
  (tables d'états, rappels) ;
- unités nommées par adresse (`gap_…`) ; îlot `access_ppp_tcp` à étendre (8C1F30F8, dictionnaire
  kana-kanji) dans `symbols/source-layout.csv` ;
- fonctions variadiques mal rendues par Ghidra (`njPrint`, `sprintf` : P2.2) ;
- outils Flycast prêts ([51]) en attente d'une séance avec l'utilisateur.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Unités (Priority: P1)
Suite des docs 52 : compilateur par fichier, familles, unités partielles.
**Independent Test**: suite de preuves ; `match_units --check` ; part des octets.

### User Story 2 - Lecteurs M et N (Priority: P2)
**Independent Test**: couverture ; deux échantillons de 20.

### User Story 3 - Bornes par pointeurs de données et unités nommées (Priority: P3)
Règle de début pour les cibles de pointeurs de données qui suivent une fin de fonction, avec
garde-fous (alignement, prologue, pas de chevauchement) ; noms d'unités `gap_…` d'après leur
contenu ; îlot `access_ppp_tcp`.
En plus : `tools/translation_units.py` doit respecter les frontières des unités prouvées (une
unité `@unit` complète est un segment fixe, FR-003). À la fin de la phase 12, l'heuristique a
regroupé 13 unités prouvées avec des voisines non prouvées (`TObject_8C032AF0` absorbe
`areas_8C033F14`, `unit_8C033C18` et `unit_8C033D18` ; `TWindowSubSymbolChatHelp` absorbe
`subcommand_handlers_8C21FB94`, `unit_8C21F858` et `TObjWarpBoss03`…) : `match_units --check`
échoue sur ces 13.
**Independent Test**: `function_bounds --check` ; `match_units --check` à 0 ; point fixe ;
nombre de débuts ajoutés et rejetés.

### User Story 4 - Variadiques et rendu Ghidra (Priority: P4)
Les fonctions variadiques (`njPrint`, `sprintf`…) sont déclarées comme telles dans Ghidra
(script d'application), pour que le dernier paramètre nommé passe sur la pile (P2.2) ; mesure
sur l'export.
**Independent Test**: exemples avant/après ; `check_types` à 0.

### User Story 5 - Analyse dynamique (Priority: P5, conditionnelle)
Séances Flycast avec l'utilisateur ([51]) : instantanés et traces, faits versionnés avec la
provenance `dynamic`. Ne démarre que si l'utilisateur est disponible ; sinon reportée.
**Independent Test**: scénarios exécutés ; faits relus.

## Requirements *(mandatory)*

- **FR-001** à **FR-007** : identiques à la phase 12 (provenance, point fixe, preuve prioritaire,
  échantillons, documentation, `docs/45`, export recommité).
- **FR-008**: Aucune séance dynamique sans l'utilisateur ; aucun fait `dynamic` sans trace citée.

## Success Criteria *(mandatory)*

- **SC-001**: ≥ 30 nouvelles unités ; part des octets recompilés en hausse d'au moins 1 point.
- **SC-002**: ≥ 1 000 nouveaux noms ; `named_pct` > 90 %.
- **SC-003**: ≥ 200 débuts de fonction ajoutés par la règle des pointeurs de données, sans
  régression des preuves ; ≥ 50 unités `gap_…` nommées.
- **SC-004**: variadiques déclarées dans Ghidra ; 3 exemples avant/après.
- **SC-005**: si séance : ≥ 10 scénarios de [51] exécutés.
- **SC-006**: point fixe en au plus 3 passages.

## Assumptions

- Phase 12 close et poussée ; budget d'usage suffisant (sinon quatre sous-agents au lieu de six).
