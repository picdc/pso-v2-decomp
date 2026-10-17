# Feature Specification: Phase 12 — unités par compilateur, champs, classes et slots restants, retour des preuves

**Feature Branch**: `011-units-fields-feedback`

**Created**: 2026-10-18

**Status**: Draft

**Input**: User description: « Une fois la phase 11 finie, enchaîne sur la phase 12 ».

## Contexte

Fin de phase 11 (chiffres exacts au bilan du journal et au tableau « Avancement » du README) :
- 85,5 % des fonctions nommées (82,9 % des octets) ; 5 390 noms par lecture ;
- 973 vtables nommées sur 1 150 ; 866 noms structurels, dont ~278 `_vNN` ;
- 8 007 signatures, dont 5 693 paramètres pointeurs typés ; `sdk.h` (50 structures) ;
- **trois compilateurs** utilisables par fichier ([50], [45] §9–10) : `mwshc` du 21 mars 2000
  (défaut), `mwshc` R3 du 12 mai 2000 (`@compiler r3`), plug-in IDE R3 du 2 juin 2000 via
  l'hôte `tools/cw_plugin_host` (`@compiler r3ide`) ; 3 202 fonctions recompilées, 7,75 % des
  octets du jeu ;
- écritures prêtes, non appliquées ([50] §6) : portes `TODoorAncient` (index `? 1 : 0`), cas 6
  (paramètre `unsigned short` chez l'appelée), `TSetEvtDestroy`, une quarantaine d'unités
  `TItemWpn*` d'après la source du slot 52 (`build/p8-us1/blk/v1.cpp`) ;
- en-têtes plus récents hors dépôt : Katana R11b (février 2001), SEGA Library 2.20 ;
- champs non repris depuis la phase 10 (1 862) ; `TRaderMapCore.current_room_index` douteux ;
- contradictions nouvelles (docs/49, docs/50) : fonctions prouvées absentes de `functions.csv`,
  `TItemObj_vfunc84`, taille de `TAdHunLicence`, `ADX_FS` décalé.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Unités par compilateur (Priority: P1)

Les écritures prêtes sont appliquées ; chaque unité choisit le compilateur qui la reproduit ;
la famille `TItemWpn*` est complétée ; les fonctions perdues par R3 (8C100470, 8C033D18,
`TItemProArmorParticle`) sont retentées pour savoir si `r3ide` peut devenir le build unique.

**Independent Test**: suite de preuves (les trois builds présents) ; `match_units --check` ;
octets avec et sans familles.

### User Story 2 - Lecteurs K et L (Priority: P2)

**Independent Test**: couverture ; deux échantillons de 20 relus.

### User Story 3 - Champs (Priority: P3)

**Independent Test**: `class_layouts --check` à 0 ; indépendance vis-à-vis de l'export ;
échantillon relu ; `current_room_index` tranché.

### User Story 4 - Classes et slots restants (Priority: P4)

**Independent Test**: vtables nommées ; `_vNN` restants ; échantillons relus.

### User Story 5 - Retour des preuves et SDK récent (Priority: P5)

Les contradictions des docs 49 et 50 reçoivent un statut et sont corrigées dans les
générateurs ; les en-têtes R11b / 2.20 affinent `sdk.h` et `sdk-prototypes.csv` (faits
versionnés, sans copie d'en-tête).

**Independent Test**: inventaire avec statut ; contrôles à 0 ; reconstruction identique sans
`../misc`.

### Edge Cases

- Une unité ne passe qu'avec un build, une autre fonction de la même unité qu'avec un autre :
  unité `@unit-partial`, écart documenté.
- Un champ d'en-tête récent contredit l'usage dans l'image : l'usage prime.

## Requirements *(mandatory)*

- **FR-001**: Résultats versionnés avec provenance, confiance et note d'indices.
- **FR-002**: Régénérable ; point fixe en au plus 3 passages, indépendant de l'export et de `../misc`.
- **FR-003**: Une preuve à l'octet prime sur toute autre source.
- **FR-004**: Échantillons de 20 relus par l'agent principal.
- **FR-005**: Documentation en français, impasses comprises ; aucun binaire propriétaire versionné ;
  tout téléchargement autre que `mwshc` / Katana SDK demande l'accord de l'utilisateur.
- **FR-006**: Chaque sous-agent lit `docs/45-codegen-patterns.md` et y verse tout pattern nouveau.
- **FR-007**: Export C et sources (`build/decomp`, `build/src`) recommités à chaque point fixe.

## Success Criteria *(mandatory)*

- **SC-001**: ≥ **40 nouvelles unités** complètes ; octets du jeu recompilés > **9 %** ; statut
  documenté de `r3ide` comme build unique.
- **SC-002**: ≥ **1 000 nouveaux noms** par lecture ; `named_pct` > **88 %** ; échantillons ≥ 18/20.
- **SC-003**: ≥ **400 nouveaux champs** ; échantillon ≥ 18/20.
- **SC-004**: ≥ **60 vtables** nommées de plus et ≥ **100 `_vNN`** remplacés ; échantillons ≥ 18/20.
- **SC-005**: toutes les contradictions des docs 49 et 50 ont un statut, ≥ 80 % corrigées ;
  `sdk.h` affiné d'après R11b/2.20.
- **SC-006**: point fixe en au plus 3 passages.

## Assumptions

- Phase 11 close et poussée ; les trois compilateurs sont présents hors dépôt.
