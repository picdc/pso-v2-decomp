# Feature Specification: Phase 4 — SDK nommé, layouts de classes, arborescence de sources, points ouverts

**Feature Branch**: `003-sdk-classes-sources`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Phase 4 de la décompilation de PSO v2 DC USA : (1) nommer les fonctions des
bibliothèques SDK Katana […] en comparant à l'octet le binaire aux bibliothèques du Katana SDK […]
récupérées hors dépôt comme mwshc, avec confiance certaine ; (2) reconstruire le layout des classes
principales […] ; (3) organiser le C exporté en arborescence de sources par classe/module […] ;
(4) solder les points ouverts des phases précédentes […]. Chaque chantier : fichiers dans symbols/
avec provenance et confiance, script intégré au pipeline, documentation française incluant les
impasses, mesure avant/après, reproductibilité vérifiée."

## Contexte

État en fin de phase 3 (`symbols/coverage-history.csv`, step `phase3-integrated`) :
- 16 956 fonctions, dont 7 790 nommées (45,9 %) et 5 305 sémantiques ;
- zone SDK : 1 272 fonctions nommées sur 3 501 ;
- zone du jeu, îlots tiers compris : 6 515 nommées sur 13 449 ;
- 46 globales typées, 592 signatures ;
- 64 fonctions prouvées identiques à l'octet.

Le C exporté est découpé par blocs de 64 Kio : un lecteur ne retrouve pas « le code de
`TObjPlayer` » à un seul endroit. Plusieurs points ouverts sont consignés dans le journal.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bibliothèques SDK nommées avec certitude (Priority: P1)

Un lecteur qui tombe sur un appel au SDK (graphismes Ninja, système Shinobi, vidéo Sofdec, son,
réseau) voit le nom officiel de la fonction, avec une confiance certaine. Il n'a plus de
`FUN_8c3xxxxx` dans les bibliothèques.

**Why this priority**: environ 2 200 fonctions anonymes de la zone SDK peuvent être nommées de
façon **certaine** en une passe, par comparaison exacte avec les bibliothèques d'origine. C'est
le meilleur rapport gain/effort qui reste. Ces noms servent aussi d'appui pour nommer les
appelants dans le code du jeu.

**Independent Test**: régénérer le projet et compter les fonctions SDK nommées. Chaque nom
est justifié par une correspondance octet par octet, relocations exceptées, avec un membre de
bibliothèque identifié.

**Acceptance Scenarios**:

1. **Given** les bibliothèques du SDK de la version utilisée par le jeu, **When** le chantier
   est terminé, **Then** chaque fonction du binaire identique à une fonction de bibliothèque
   porte son nom, avec sa provenance (bibliothèque, membre, version) et la confiance `certain`.
2. **Given** une fonction de bibliothèque présente en plusieurs versions (R9/R10.1/R11), **When**
   la comparaison est faite, **Then** la version qui correspond est consignée. Si aucune ne
   correspond exactement, la fonction n'est pas nommée et l'écart est documenté.
3. **Given** les noms déjà posés par signatures CRC (phase 1), **When** ils sont confrontés aux
   correspondances exactes, **Then** les noms confirmés passent à `certain` et les contradictions
   sont listées.

---

### User Story 2 - Layout des classes principales (Priority: P2)

Un lecteur qui ouvre une méthode de `TObjPlayer`, d'un ennemi, d'un item ou d'une fenêtre voit
`this->champ` au lieu de `*(int *)(this + 0x3c4)`, pour les champs établis.

**Why this priority**: c'est le gain de lisibilité le plus large après le nommage. Il s'appuie
sur la hiérarchie (phase 2), les globales et les preuves (phase 3).

**Independent Test**: pour chaque classe traitée, la taille d'allocation et l'héritage sont
cohérents avec le code. On compte les accès `this->champ` dans le C exporté avant et après.

**Acceptance Scenarios**:

1. **Given** l'en-tête `TObject` (question ouverte : 0x1C ou 0x20 octets, `u16` en `+0x1E`),
   **When** le chantier est terminé, **Then** la question est tranchée avec des preuves : code,
   dumps et, si possible, recompilation identique.
2. **Given** une classe traitée, **When** son layout est appliqué, **Then** les classes
   dérivées héritent de ses champs, et la taille de chaque classe concrète égale la taille
   allouée par sa fabrique.
3. **Given** un champ proposé, **When** il est retenu, **Then** il a une source (écriture du
   constructeur, accesseur, valeur dans les dumps, preuve) et une confiance.

---

### User Story 3 - Arborescence de sources navigable (Priority: P3)

Un lecteur parcourt le C décompilé comme un projet de sources. Il a un fichier par classe ou
par module logique (code du jeu, runtime, SDK par bibliothèque), des en-têtes générés pour les
types et les prototypes, et un index qui permet de trouver une fonction par nom, adresse ou
classe.

**Why this priority**: c'est la forme du livrable final. Sa valeur augmente à mesure que les
noms et les types s'améliorent ; elle vient donc après les chantiers de contenu.

**Independent Test**: on génère l'arborescence et on vérifie que chaque fonction de l'export
apparaît exactement une fois, que l'index renvoie au bon fichier, et que deux générations
successives sont identiques.

**Acceptance Scenarios**:

1. **Given** l'export complet, **When** l'arborescence est générée, **Then** 100 % des
   fonctions sont placées une seule fois, et le placement suit une règle documentée : classe
   propriétaire, bibliothèque SDK, module par plage, ou « non classé ».
2. **Given** l'index, **When** on cherche une fonction par nom ou par adresse, **Then** on
   obtient son fichier et sa position.

---

### User Story 4 - Points ouverts soldés (Priority: P4)

Un mainteneur ne trouve plus de dettes non traitées dans le journal. Chaque point ouvert des
phases 1 à 3 est corrigé, ou bien déclaré hors de portée avec une justification.

**Why this priority**: ce sont des dettes de qualité qui faussent des mesures ou des contrôles.
Elles sont individuellement petites.

**Independent Test**: on prend la liste des points ouverts du journal ; chacun est marqué
corrigé, avec sa preuve, ou abandonné, avec sa raison.

**Acceptance Scenarios**:

1. **Given** le contrôle des accès aux champs de `check_types` (inopérant sur un export typé),
   **When** il est corrigé, **Then** il compte de nouveau les accès des handlers et en rapporte
   le résultat.
2. **Given** les 102 fonctions perdues à la fondation, les bornes erronées (ex. `8C033490`), les
   61 vtables sans constructeur, les 7 vtables orphelines et les initialiseurs statiques sans
   fonction, **When** le chantier est terminé, **Then** chacun est expliqué et corrigé, ou bien
   déclaré non corrigible avec sa raison.

### Edge Cases

- Une fonction de bibliothèque est inlinée ou liée en partie : elle n'est pas comparable
  entière. On la documente, sans la nommer par correspondance partielle.
- Deux membres de bibliothèque donnent des octets identiques (fonctions triviales) : on ne
  nomme pas, sauf si un seul est atteignable par le graphe d'appels. Le cas est consigné.
- Un champ de classe a un type différent selon la classe dérivée (union de fait) : on le
  documente et on ne lui donne pas de type précis.
- Une fonction appartient à plusieurs classes (méthode héritée partagée) : elle est placée dans
  le fichier de la classe qui la définit, et l'index la référence depuis les autres.
- Un point ouvert révèle un défaut plus profond : il est replanifié et documenté, sans être
  contourné.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chaque chantier DOIT écrire ses résultats dans des fichiers texte versionnés de
  `symbols/`, avec provenance et confiance, selon les contrats existants ou une extension
  documentée.
- **FR-002**: Chaque chantier qui modifie le projet d'analyse ou l'export DOIT être branché dans
  le pipeline complet.
- **FR-003**: Les sorties DOIVENT être déterministes : une seconde reconstruction redonne des
  fichiers de symboles et une arborescence identiques.
- **FR-004**: Aucun nom établi de confiance supérieure ne DOIT être écrasé. Les règles
  d'application existantes s'appliquent.
- **FR-005**: Le chantier 1 NE DOIT nommer une fonction SDK qu'en cas de correspondance exacte,
  relocations exceptées. Les bibliothèques restent hors du dépôt, et leur provenance et leurs
  empreintes sont documentées.
- **FR-006**: Le chantier 2 DOIT justifier chaque champ et vérifier les tailles de classes
  contre les tailles d'allocation.
- **FR-007**: Le chantier 3 DOIT placer chaque fonction exactement une fois et produire un
  index nom/adresse/classe → fichier.
- **FR-008**: Le chantier 4 DOIT traiter chaque point ouvert listé dans la spec et dans le
  journal, avec un statut final.
- **FR-009**: La couverture DOIT être mesurée avant et après chaque chantier.
- **FR-010**: Chaque chantier DOIT être documenté en français, impasses comprises.

### Key Entities

- **Correspondance SDK** : adresse, bibliothèque, membre, version du SDK, symbole, octets
  comparés, octets masqués.
- **Champ de classe** : classe, offset, type, nom, source, confiance.
- **Fichier source généré** : chemin, règle de placement, fonctions contenues.
- **Point ouvert** : description, origine (phase, document), statut, preuve ou raison.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Au moins **70 %** des fonctions de la zone SDK sont nommées (contre 36 %), avec des
  noms de confiance certaine pour toutes les nouvelles.
- **SC-002**: La part totale de fonctions nommées dépasse **55 %** (contre 45,9 %).
- **SC-003**: Au moins **10 classes** ont un layout appliqué. La question de l'en-tête `TObject`
  est tranchée, et les accès `this->champ` dans l'export augmentent d'au moins 2 000.
- **SC-004**: 100 % des fonctions de l'export sont placées une fois dans l'arborescence, et
  l'index résout 100 % des noms et des adresses.
- **SC-005**: 100 % des points ouverts listés ont un statut final, corrigé ou abandonné avec
  justification.
- **SC-006**: Une seconde reconstruction complète redonne des fichiers de symboles et une
  arborescence identiques.

## Assumptions

- Les bibliothèques du Katana SDK (`.lib` Hitachi et/ou `.a` ELF, R9/R10.1/R11) sont
  accessibles dans la même archive publique que `mwshc` (Kochise/dreamcast-docs). Elles sont
  récupérées **hors dépôt**, comme `mwshc` en phase 2 et dans le même but d'analyse, sans
  redistribution. Si le format des `.lib` Hitachi (SYSROF) n'est pas lisible, on se rabat sur
  les `.a`/ELF et on documente la limite.
- Le jeu a été lié avec un SDK postérieur à R10.1 (Shinobi 1.757, octobre 2000). Une partie des
  fonctions peut ne correspondre à aucune version disponible : c'est une limite connue et
  acceptée.
- L'arborescence générée est un artefact dérivé : elle reste dans `build/`. Seuls le
  générateur et l'index des règles sont versionnés (constitution, principe I).
- Les conventions des phases 2 et 3 sont reconduites : copies Ghidra par sous-agent,
  intégration par l'agent principal, commits à chemins explicites.
