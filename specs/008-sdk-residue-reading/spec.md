# Feature Specification: Phase 9 — résidu du SDK, lecture et recompilation, suite

**Feature Branch**: `008-sdk-residue-reading`

**Created**: 2026-10-17

**Status**: Draft

**Input**: User description: « Une fois fini, enchaîne sur la phase 9 » — suite de la phase 8,
chantiers choisis d'après son bilan.

## Contexte

Fin de phase 8 : 13 860 fonctions nommées sur 19 334 (71,7 %, dont 2 328 par lecture), 1 003
champs, 399 globales, 1 834 fonctions recompilées (158 unités, 5,2 % des octets du jeu, 4,2 %
hors familles générées), 5 458 signatures dont 342 pointeurs typés.

Limites constatées :
- **677 fonctions de la zone SDK** restent anonymes (ADXT, Shinobi `gdFs`/`bu`/`syHw`,
  Kamui2, réseau `nt*`, modem) faute de bibliothèque de la bonne version ; les lecteurs ont
  repéré des cas (`syRtcGetDate`, `ADXT_Stop`/`ADXT_Destroy`, `njCnkSetSimpleMultiLight*`) et
  des étiquettes probablement fausses (`njCnkSetEasyMultiLight*`) ;
- environ 5 400 fonctions du jeu encore anonymes ;
- 5 750 champs `f_XXXX` ;
- la part recompilée écrite à la main progresse plus lentement que les familles générées.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recompilation, suite (Priority: P1)

Un contributeur dispose de nouvelles unités complètes, avec une part écrite à la main en
hausse.

**Independent Test**: suite de preuves ; `match_units` ; part des octets, avec et sans familles
générées.

---

### User Story 2 - Lecteurs E et F (Priority: P2)

Un lecteur voit 1 000 noms de rôle de plus.

**Independent Test**: couverture ; deux échantillons de 20 relus par l'agent principal.

---

### User Story 3 - Champs, suite (Priority: P3)

Un lecteur voit 400 champs de plus nommés par leur rôle.

**Independent Test**: `class_layouts --check` à 0 ; indépendance vis-à-vis de l'export ;
échantillon ≥ 18/20.

---

### User Story 4 - Résidu du SDK (Priority: P4)

Un lecteur voit les fonctions anonymes de la zone SDK nommées d'après l'API publique du Katana
SDK (en-têtes, chaînes de version, conventions), sans nouvelle bibliothèque binaire, et les
étiquettes SDK fausses corrigées.

**Why this priority**: le SDK structure tout le bas niveau (son, fichiers, vidéo, réseau) ; un
nom d'API publique rend lisibles tous ses appelants du jeu.

**Independent Test**: noms ajoutés ; contrôle de cohérence avec les prototypes des en-têtes
(arité, retour) ; échantillon ≥ 18/20.

**Acceptance Scenarios**:

1. **Given** une fonction anonyme de la zone SDK, **When** son module et son rôle sont établis
   (chaînes, voisinage dans la section, appels vers des fonctions nommées, prototype d'en-tête
   compatible), **Then** elle reçoit le nom de l'API, `probable`, avec les indices.
2. **Given** une étiquette SDK contredite par le code, **When** elle est vérifiée, **Then** elle
   est corrigée dans le générateur concerné, avec la preuve.

### Edge Cases

- Deux fonctions SDK candidates au même nom d'API : aucune n'est nommée, le conflit est consigné.
- Un nom SDK par analyse contredit une correspondance exacte (`sdk-exact`) : la correspondance
  exacte prime.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Résultats versionnés avec provenance, confiance et note d'indices.
- **FR-002**: Régénérable par les outils versionnés ; point fixe en au plus 3 passages,
  indépendant des noms visibles dans l'export.
- **FR-003**: Aucune nouvelle bibliothèque ou binaire propriétaire téléchargé sans accord de
  l'utilisateur ; les en-têtes déjà présents hors dépôt peuvent être lus.
- **FR-004**: Échantillons de 20 relus par l'agent principal pour chaque chantier de lecture.
- **FR-005**: Mesures avant/après ; documentation en français, impasses comprises.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: ≥ **60 nouvelles unités complètes** ; ≥ **250 nouvelles fonctions écrites à la
  main** ; part des octets du jeu > **6,5 %** (et > 5 % hors familles générées).
- **SC-002**: ≥ **1 000 nouveaux noms** par lecture ; `named_pct` > **75 %** ; deux
  échantillons ≥ 18/20.
- **SC-003**: ≥ **400 nouveaux champs** (≥ 1 403) ; échantillon ≥ 18/20.
- **SC-004**: ≥ **250 fonctions SDK** nommées par analyse (sur 677) ; étiquettes fausses
  corrigées ; échantillon ≥ 18/20.
- **SC-005**: point fixe en au plus 3 passages.

## Assumptions

- Phase 8 close et poussée ; conventions reconduites.
- Aucun en-tête du SDK n'est disponible hors dépôt : la référence d'API est formée par
  `dc-re-ghidra/sdk-symbols.txt`, les symboles des bibliothèques R10.1 déjà présentes et les
  noms déjà appariés ; une API absente de R10.1 est nommée d'après les chaînes et le voisinage,
  en `probable`.
