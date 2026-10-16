# Feature Specification: Phase 7 — unités recompilées, noms et signatures par analyse, dette

**Feature Branch**: `006-units-signatures-debt`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Continue sur la suite du projet" — suite des phases 1 à 6, chantiers
choisis d'après le bilan et les points ouverts de la phase 6.

## Contexte

Fin de phase 6 :
- 19 276 fonctions, 11 923 nommées (61,9 %), 9 450 sémantiques ; 7 300 encore anonymes ;
- 771 fonctions recompilées à l'identique, dont 225 écrites à la main (1,87 % des octets du
  jeu) ; aucune **unité de traduction** n'est encore recompilée en entier ;
- seulement **592 signatures** typées (handlers réseau et opcodes de quête) : les 449 fonctions
  nommées par analyse et les milliers de méthodes n'ont pas de prototype ;
- neuf points ouverts listés au journal (classes à reporter, plage de la libc, règle
  `ctor-init`, `current_area`, 54 fonctions manquantes, préfixe de 8C05B4C8, pivots,
  régénération de `gen_types`, doublons de noms de classe).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Unités de traduction recompilées en entier (Priority: P1)

Un contributeur dispose, pour quelques unités de traduction, d'une source qui recompile **toutes**
les fonctions de l'unité à l'identique, dans l'ordre de l'image : c'est le premier pas vers un
binaire reconstruit.

**Why this priority**: c'est la décompilation au sens strict, unité par unité ; elle fixe aussi
l'ordre des fonctions et les données locales de l'unité.

**Independent Test**: la suite de preuves passe ; un contrôle vérifie que chaque fonction des
unités déclarées complètes est recompilée, et mesure la part des octets du jeu.

**Acceptance Scenarios**:

1. **Given** une unité de `symbols/translation-units.csv`, **When** elle est déclarée complète,
   **Then** toutes ses fonctions sont recompilées à l'identique et le contrôle le vérifie.
2. **Given** une fonction qui résiste, **When** l'unité ne peut être complétée, **Then** l'écart
   est consigné et l'unité reste partielle.

---

### User Story 2 - Fonctions nommées par lecture (suite) (Priority: P2)

Un lecteur voit un nom de rôle pour 800 fonctions anonymes de plus, par appels décroissants,
réparties entre deux lecteurs indépendants sur deux moitiés de l'espace du jeu.

**Why this priority**: la lecture est la seule source de noms qui reste ; elle a donné 449 noms
de qualité en phase 6.

**Independent Test**: couverture mesurée ; échantillon de 20 relu par l'agent principal pour
chaque lecteur (≥ 18/20).

**Acceptance Scenarios**:

1. **Given** une fonction anonyme, **When** son rôle est établi, **Then** elle reçoit un nom avec
   la note d'indices.
2. **Given** un rôle incertain, **When** elle est examinée, **Then** elle n'est pas nommée.

---

### User Story 3 - Signatures par analyse (Priority: P3)

Un lecteur voit le prototype (types des paramètres et du retour) des fonctions nommées les plus
appelées, et le C décompilé propage ces types aux appelants.

**Why this priority**: sans prototype, Ghidra montre `param_1`, `undefined4` et des casts ; un
prototype juste améliore chaque site d'appel.

**Independent Test**: on compte les signatures ; `check_types` reste à 0 ; échantillon de 20
relu (≥ 18/20) ; les signatures confirmées par une recompilation passent en `certain`.

**Acceptance Scenarios**:

1. **Given** une fonction nommée dont les paramètres sont lus dans le code (registres r4–r7,
   largeur d'accès, type pointé), **When** la signature est écrite, **Then** elle est appliquée
   et ses types existent dans les en-têtes.
2. **Given** une signature contredite par une recompilation, **When** elle est vérifiée,
   **Then** elle est corrigée.

---

### User Story 4 - Dette des phases précédentes (Priority: P4)

Les neuf points ouverts de la phase 6 sont soldés (corrigés ou écartés avec justification).

**Why this priority**: ils faussent des noms (classes en double, préfixes faux), laissent des
fonctions non détectées et fragilisent la reproductibilité.

**Independent Test**: chaque point a un statut et une preuve ; le pipeline converge.

**Acceptance Scenarios**:

1. **Given** un point ouvert, **When** il est traité, **Then** sa correction est dans un
   générateur (pas une édition manuelle d'une sortie), ou son abandon est justifié.

### Edge Cases

- Deux lecteurs nomment la même fonction : la plus haute confiance gagne, sinon l'agent principal
  tranche et consigne.
- Une signature change le C de façon incohérente (cast impossible, champ inexistant) : elle est
  retirée.
- Un renommage de globale ou de classe casse une référence textuelle dans un autre fichier : les
  références sont mises à jour par le générateur concerné.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Résultats dans des fichiers versionnés de `symbols/` ou `tests/`, avec provenance,
  confiance et note d'indices.
- **FR-002**: Les nouveaux fichiers sont lus par les générateurs ; point fixe en au plus
  3 passages.
- **FR-003**: Aucun nom ni type de confiance supérieure écrasé ; une preuve prime.
- **FR-004**: Échantillon de 20 relu par l'agent principal pour chaque chantier de lecture.
- **FR-005**: Mesures avant/après (fonctions nommées, signatures, fonctions et octets
  recompilés, unités complètes).
- **FR-006**: Documentation en français, impasses comprises.

### Key Entities

- **CompleteUnit** : unité de traduction, fichier source, fonctions, octets.
- **AnalysisName** (phase 6), **AnalysisSignature** : adresse, nom, prototype, provenance,
  confiance, note.
- **OpenPoint** : identifiant, statut, preuve.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Au moins **3 unités de traduction** recompilées en entier, au moins **250 nouvelles
  fonctions** écrites à la main, et la part des octets du jeu recompilée dépasse **3 %**.
- **SC-002**: Au moins **800 nouveaux noms** par analyse ; `named_pct` > **65 %** ; échantillon
  ≥ 18/20 pour chaque lecteur.
- **SC-003**: Au moins **500 nouvelles signatures** (592 → ≥ 1 092) ; `check_types` à 0 ;
  échantillon ≥ 18/20.
- **SC-004**: Les **9 points ouverts** ont un statut justifié ; au moins 7 sont corrigés.
- **SC-005**: Point fixe en au plus 3 passages, sans étape manuelle (`gen_types` compris).

## Assumptions

- Phase 6 close et poussée ; conventions reconduites (copies Ghidra par sous-agent, sous-agents
  sans commit, intégration et relecture par l'agent principal, commits à chemins explicites).
- Les noms `X_update_<ADDR>` restants sont gardés par défaut et remplacés quand la lecture
  établit un rôle.
