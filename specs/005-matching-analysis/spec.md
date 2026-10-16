# Feature Specification: Phase 6 — recompilation à l'identique, nommage par analyse, rôles des champs, globales

**Feature Branch**: `005-matching-analysis`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Lance une phase 6 avec speckit et les sous-agents" — suite des
phases 1 à 5. Les chantiers sont choisis d'après les limites mesurées en fin de phase 5.

## Contexte

Fin de phase 5 :
- 19 276 fonctions, 11 500 nommées (59,7 %), 9 027 sémantiques ; 7 692 encore anonymes, dont
  **1 464 appelées à au moins 5 endroits** (la plus appelée, 8C0DCB58, à 662) ;
- les générateurs automatiques plafonnent : les règles de propagation restantes échouent à
  l'échantillon. Les noms qui manquent ne se déduisent plus que **par lecture du code** ;
- 362 champs nommés, dont 168 portent un nom de type et non un rôle ;
- 46 globales nommées ; des pointeurs `.bss` vers des fichiers chargés dans le tas
  (`ItemPMT`, `BattleParam`) sont repérés mais pas posés ;
- **20 fonctions** seulement sont recompilées à l'identique avec `mwshc` 2.4. C'est pourtant la
  seule forme de décompilation vérifiable à l'octet ;
- 381 noms `X_update_<ADDR>` exacts mais génériques (décision de l'utilisateur en attente :
  par défaut ils sont gardés, et ce chantier les remplace là où la lecture donne mieux).

Lecteurs visés : humains ou agents qui lisent le C décompilé, écrivent des patchs ou
poursuivent la décompilation à l'identique.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sources recompilées à l'identique (Priority: P1)

Un contributeur dispose de sources C/C++ qui, compilées avec le compilateur d'origine, donnent
le code de l'image à l'octet près (relocations masquées), regroupées par classe, et d'une
mesure de la part du jeu ainsi décompilée.

**Why this priority**: c'est la décompilation au sens strict, et la seule vérifiable à l'octet.
Chaque fonction recompilée prouve aussi ses noms, types et layouts.

**Independent Test**: la suite de preuves passe, compte au moins 100 fonctions recompilées et
donne la part des octets du jeu couverte. Chaque nouveau fichier a son hypothèse.

**Acceptance Scenarios**:

1. **Given** une fonction du jeu de petite taille dont la classe est typée, **When** sa source
   est écrite, **Then** sa compilation correspond à l'octet et le fichier cite les symboles
   qu'il confirme.
2. **Given** une source qui correspond, **When** on change une seule hypothèse (type, offset,
   drapeau), **Then** la contre-épreuve échoue comme prévu.
3. **Given** une fonction qui ne correspond pas malgré plusieurs essais, **When** le chantier
   l'abandonne, **Then** l'écart (ordonnancement, allocation de registres…) est consigné.

---

### User Story 2 - Fonctions pivots nommées par analyse (Priority: P2)

Un lecteur voit un nom de rôle pour les fonctions anonymes les plus appelées du jeu
(utilitaires mathématiques, accès aux listes d'objets, gestion de fenêtres, son…), établi par
la lecture de leur code et de leurs usages, avec la justification.

**Why this priority**: une fonction appelée 300 fois et anonyme rend illisibles 300 sites ;
nommer les pivots démultiplie la lisibilité, et la propagation existante en dérive d'autres
noms.

**Independent Test**: on compte les noms par analyse et la couverture totale. Un échantillon
aléatoire de 20 noms est relu de façon indépendante (≥ 18 cohérents).

**Acceptance Scenarios**:

1. **Given** une fonction anonyme très appelée, **When** son code et ses usages sont lus,
   **Then** elle reçoit un nom de rôle, avec dans la note les indices (chaînes, appels SDK,
   champs, constantes, appelants).
2. **Given** une fonction dont le rôle reste incertain, **When** elle est examinée, **Then**
   elle n'est pas nommée, ou l'est avec une confiance `possible` exclue du compte.
3. **Given** un nom générique `X_update_<ADDR>`, **When** la lecture établit le rôle, **Then**
   le nom de rôle le remplace.

---

### User Story 3 - Rôles des champs (Priority: P3)

Un lecteur voit `this->target`, `this->hp_max` ou `this->anim_frame` plutôt qu'un nom de type
(`this->particle_ctrl_2`) ou un offset (`this->f_0334`), pour les champs les plus accédés.

**Why this priority**: l'objectif de 500 champs n'a pas été atteint en phase 5 ; les champs
restants se nomment par lecture des accès.

**Independent Test**: on compte les champs nommés et les noms de type remplacés ; un
échantillon de 20 est relu (≥ 18 cohérents).

**Acceptance Scenarios**:

1. **Given** un champ très accédé, **When** ses lectures et écritures sont lues, **Then** il
   reçoit un nom de rôle hérité par les classes dérivées, avec les indices.
2. **Given** un champ nommé par son type, **When** son rôle est établi, **Then** le nom de
   rôle remplace le nom de type.

---

### User Story 4 - Globales du jeu (Priority: P4)

Un lecteur voit les variables globales les plus référencées (singletons, compteurs, pointeurs
vers les fichiers de paramètres chargés en mémoire, états de partie) nommées et typées.

**Why this priority**: les globales structurent l'état du jeu ; elles sont peu nombreuses
mais très référencées.

**Independent Test**: on compte les globales nommées et typées ; chacune est contrôlée sur les
23 dumps (valeurs cohérentes avec le type) ; un échantillon de 20 est relu.

**Acceptance Scenarios**:

1. **Given** un pointeur `.bss` vers un fichier de paramètres chargé dans le tas, **When** le
   contenu pointé dans les dumps correspond au format connu, **Then** la globale est nommée et
   typée.
2. **Given** une globale très référencée, **When** son usage est lu, **Then** elle est nommée
   avec la justification, et le contrôle des dumps passe.

### Edge Cases

- Deux chantiers proposent un nom pour le même symbole : la confiance la plus haute gagne ;
  une preuve par recompilation l'emporte sur tout.
- Une recompilation à l'identique contredit un nom ou un type existant : le symbole est
  corrigé et la correction consignée.
- Une fonction pivot est en réalité une fonction SDK non reconnue : elle est signalée, pas
  nommée comme fonction du jeu.
- Un nom par analyse entre en collision avec un nom existant : suffixe ou nom plus précis,
  jamais d'écrasement silencieux.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chaque chantier DOIT écrire ses résultats dans des fichiers texte versionnés de
  `symbols/` ou `tests/`, avec provenance, confiance et justification.
- **FR-002**: Les nouveaux fichiers DOIVENT être lus par les générateurs existants (une seule
  source de vérité par sortie), et le pipeline DOIT converger en au plus 3 passages.
- **FR-003**: Aucun nom de confiance supérieure ne DOIT être écrasé ; une preuve par
  recompilation prime.
- **FR-004**: Toute source recompilée DOIT correspondre à l'octet (hors relocations) et être
  vérifiée par la suite de preuves.
- **FR-005**: Tout nom par analyse DOIT citer ses indices ; un échantillon de 20 par chantier
  DOIT être relu par un autre agent que son auteur.
- **FR-006**: Chaque globale nommée DOIT passer le contrôle sur les 23 dumps.
- **FR-007**: La couverture (fonctions, champs, globales, fonctions recompilées et octets)
  DOIT être mesurée avant et après.
- **FR-008**: Chaque chantier DOIT être documenté en français, impasses comprises.

### Key Entities

- **MatchedFunction** : adresse, fichier source, hypothèses confirmées.
- **AnalysisName** : adresse, nom, indices, confiance.
- **FieldRole** : classe, offset, nom, indices, confiance.
- **Global** : adresse, nom, type, indices, contrôle des dumps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Au moins **100 fonctions** du jeu recompilées à l'identique (contre 20), avec au
  moins 3 nouvelles contre-épreuves, et la part des octets du jeu recompilée mesurée.
- **SC-002**: Au moins **400 fonctions** nommées par analyse, en priorité les plus appelées ;
  la part totale de fonctions nommées dépasse **61 %** ; échantillon relu ≥ 18/20.
- **SC-003**: Au moins **500 champs** nommés au total (contre 362), dont au moins 60 noms de
  type remplacés par un rôle ; échantillon relu ≥ 18/20.
- **SC-004**: Au moins **150 globales** nommées et typées (contre 46), dont les pointeurs vers
  les fichiers de paramètres ; contrôle des dumps sans erreur ; échantillon relu ≥ 18/20.
- **SC-005**: Le pipeline atteint un point fixe en au plus 3 passages.

## Assumptions

- La phase 5 est close (point fixe, bilan, push) ; les sous-agents partent de l'export et des
  symboles à ce point.
- Les noms par analyse sont établis par des agents qui lisent le C décompilé et le SH-4 ; ils
  ne disposent d'aucun nom d'origine : la confiance est au plus `probable`, sauf preuve.
- `mwshc` reste hors dépôt (décision de l'utilisateur, phase 3) ; la suite de preuves est
  optionnelle dans le pipeline.
- Les 381 noms `X_update_<ADDR>` sont gardés par défaut (pas de réponse de l'utilisateur) ;
  le chantier 2 les remplace là où un rôle est établi.
- Conventions reconduites : copies Ghidra par sous-agent, sous-agents sans commit,
  intégration et vérification indépendante par l'agent principal, commits à chemins
  explicites, push après chaque chantier.
