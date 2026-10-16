# Feature Specification: Phase 3 — fonctions non virtuelles, globales, preuves par recompilation, image vierge

**Feature Branch**: `002-functions-globals-proof`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Phase 3 de la décompilation de PSO v2 DC USA : (1) nommer les fonctions
non virtuelles pour dépasser 45 % de fonctions nommées […] (2) typer les variables globales […]
(3) vérifier des hypothèses de types et de signatures par recompilation avec mwshc 2.4 […]
(4) obtenir une image vierge de l'exécutable depuis le disque […]. Chaque chantier : fichiers
dans symbols/ avec provenance et confiance, script de réapplication intégré au pipeline,
documentation française incluant les impasses, mesure de couverture avant/après."

## Contexte

État en fin de phase 2 (`symbols/coverage-history.csv`, step `phase2-integrated`) :
- 16 407 fonctions, dont 6 987 nommées (42,6 %, et 37,2 % des octets) ;
- 4 496 noms sémantiques ;
- 858/1150 vtables nommées ;
- 592 signatures.

Le compilateur `mwshc` 2.4 est identifié et utilisable pour vérifier (`tools/mw_compare.py`, 3
fonctions identiques à l'octet). La baserom vient d'un dump RAM qui contient un état d'exécution.
Les lecteurs visés restent les personnes, humaines ou agents, qui lisent le C décompilé ou
écrivent des patchs.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fonctions non virtuelles nommées (Priority: P1)

Un lecteur parcourt le code d'une zone du jeu (création d'ennemis, gestion d'objets, menus). Les
fonctions appelées portent des noms qui disent ce qu'elles font, et pas seulement `FUN_8c…`.

**Why this priority**: 57 % des fonctions sont encore anonymes, et ce sont surtout des fonctions
non virtuelles. C'est la plus grosse réserve de lisibilité, et la cible chiffrée de la phase 2
(45 %) n'a pas été atteinte.

**Independent Test**: régénérer le projet et mesurer la part de fonctions nommées. Chaque nouveau
nom a une provenance et une justification vérifiable : appelant, chaîne, donnée référencée.

**Acceptance Scenarios**:

1. **Given** les constructeurs connus (914) et les tables qui les appellent, **When** le chantier
   est terminé, **Then** les fabriques et tables de création sont nommées, et chaque entrée d'une
   table pointe vers une classe nommée quand celle-ci est connue.
2. **Given** une fonction qui référence une chaîne de debug ou de journal explicite, **When** le
   chantier est terminé, **Then** elle porte un nom dérivé de cette chaîne, avec la confiance
   correspondante.
3. **Given** un échantillon aléatoire de 20 nouveaux noms (graine publiée), **When** on les relit
   à la main, **Then** au moins 18 sont jugés cohérents avec le code.

---

### User Story 2 - Variables globales typées (Priority: P2)

Un lecteur voit `player_array[slot]->ply_item` plutôt que
`*(int *)(*(int *)(0x8c42d92c + slot*4) + 0xbc8)`.

**Why this priority**: c'est un gain de lisibilité transverse et peu coûteux, qui s'appuie sur les
types de la phase 2.

**Independent Test**: dans le C exporté, les accès aux globales typées affichent des noms et des
champs. On compte les références de globales nommées avant et après.

**Acceptance Scenarios**:

1. **Given** les globales connues (`player_array`, `local_slot`, `difficulty`, bornes du heap,
   tables de handlers…), **When** elles sont appliquées, **Then** elles ont un nom et un type, et
   au moins une fonction d'exemple par globale montre l'accès typé.
2. **Given** une globale proposée par une nouvelle analyse, **When** elle est retenue, **Then** sa
   valeur est cohérente avec les dumps RAM (type pointeur ou entier plausible).

---

### User Story 3 - Preuves par recompilation (Priority: P3)

Un mainteneur dispose d'une suite de fonctions recompilées à l'identique, chacune accompagnée de
l'hypothèse qu'elle confirme : signé ou non signé, taille de champ, offset de vtable, ordre des
membres.

**Why this priority**: c'est ce qui transforme des hypothèses `probable` en `certain`. Le gain de
fiabilité est réel, mais il touche peu de fonctions.

**Independent Test**: la suite se rejoue d'une commande, et toutes les fonctions sont identiques
à l'octet. Pour chaque fonction, la confiance du symbole confirmé est mise à jour.

**Acceptance Scenarios**:

1. **Given** la suite de preuves, **When** on la rejoue, **Then** chaque fonction est identique à
   l'octet. Chaque fonction dit quelle hypothèse elle confirme, et pour au moins un cas, une
   variante qui la contredit échoue (contre-épreuve).
2. **Given** une preuve qui touche un type ou une signature existants, **When** elle passe,
   **Then** l'entrée correspondante de la base de symboles passe à `certain`, avec la preuve en
   référence.

---

### User Story 4 - Image vierge depuis le disque (Priority: P4)

Un mainteneur reconstruit l'image de l'exécutable directement depuis le disque, sans dump RAM. Il
sait exactement en quoi elle diffère de la baserom actuelle : données initiales, `.bss`, patchs.

**Why this priority**: l'image actuelle convient au nommage. Une image vierge sert surtout la
reproductibilité, puisqu'elle supprime la dépendance aux dumps, et la justesse des valeurs
initiales des données.

**Independent Test**: on produit l'image et on la compare octet par octet à la baserom ; toutes
les différences sont classées. Ou bien l'échec est documenté avec les pistes restantes.

**Acceptance Scenarios**:

1. **Given** le CDI de l'Enhancement Pack, **When** le chantier est terminé, **Then** une image
   décodée existe et son code est identique à la baserom, à l'exception de zones classées et
   expliquées. Sinon, un document explique pourquoi c'est impossible avec les fichiers
   disponibles.
2. **Given** une image vierge validée, **When** on reconstruit le pipeline, **Then** on peut
   choisir l'image source (dump ou disque) sans autre changement.

### Edge Cases

- Une table de création contient des pointeurs vers des fonctions qui ne sont pas des
  constructeurs (wrappers d'allocation, fabriques) : on nomme le wrapper d'après la classe qu'il
  construit, avec une confiance adaptée.
- Deux chaînes de debug différentes sont référencées par la même fonction : on choisit le nom
  avec une règle déterministe, et l'autre est consignée en note.
- Une globale est utilisée avec plusieurs types incompatibles : on ne la type pas, et le conflit
  est documenté.
- Une fonction recompilée diffère seulement par l'allocation de registres : c'est un échec, sans
  exception. L'écart est documenté dans la suite comme hypothèse non confirmée.
- L'Enhancement Pack a modifié l'exécutable : les différences sont classées comme « patch EP »
  et non comme erreurs de décodage.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chaque chantier DOIT écrire ses résultats dans des fichiers texte versionnés de
  `symbols/`, au format du contrat de la phase 2 (`specs/001-…/contracts/symbol-files.md`) ou
  d'une extension documentée. Chaque entrée porte une provenance et une confiance.
- **FR-002**: Chaque chantier qui modifie le projet d'analyse DOIT fournir un script de
  réapplication branché dans le pipeline complet.
- **FR-003**: Les sorties DOIVENT être déterministes. Une seconde reconstruction DOIT redonner
  des fichiers de symboles identiques.
- **FR-004**: Aucun nom `USER_DEFINED`/`IMPORTED` ne DOIT être écrasé. Les règles d'application
  de la phase 2 s'appliquent.
- **FR-005**: Le chantier 1 DOIT documenter chaque source de noms (appelants de constructeurs,
  chaînes, données nommées, graphe d'appels), avec sa règle et son taux d'erreur estimé sur
  échantillon.
- **FR-006**: Le chantier 2 DOIT vérifier chaque globale typée contre au moins un dump RAM.
- **FR-007**: Le chantier 3 DOIT fournir une suite rejouable d'une commande, avec pour chaque
  fonction l'hypothèse confirmée. Au moins une contre-épreuve DOIT être incluse.
- **FR-008**: Le chantier 4 DOIT produire l'image et un rapport de différences classé, ou un
  rapport d'échec étayé. Aucun binaire propriétaire ne DOIT être versionné.
- **FR-009**: La couverture DOIT être mesurée avant et après chaque chantier, et consignée dans
  l'historique de couverture et dans le journal.
- **FR-010**: Chaque chantier DOIT être documenté en français dans un document numéroté, avec
  ses impasses.

### Key Entities

- **Fonction nommée** : adresse, nom, source du nom (appelant, chaîne, donnée, propagation),
  provenance, confiance, justification.
- **Globale** : adresse, nom, type, valeur observée dans les dumps, provenance, confiance.
- **Preuve** : fichier source, fonctions et adresses, hypothèse confirmée, contre-épreuve,
  résultat.
- **Image source** : origine (dump ou disque), empreinte, différences classées avec la baserom.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La part de fonctions nommées dépasse **45 %** (contre 42,6 %).
- **SC-002**: Au moins **500** fonctions passent d'anonymes à nommées avec un nom sémantique. Les
  noms structurels de vtable ne comptent pas.
- **SC-003**: Au moins **18 sur 20** noms d'un échantillon aléatoire publié sont jugés
  cohérents à la relecture.
- **SC-004**: Au moins **15** globales sont nommées et typées, chacune vérifiée sur un dump.
- **SC-005**: La suite de preuves compte au moins **10** fonctions identiques à l'octet,
  couvrant au moins 3 types d'hypothèses, et au moins 1 contre-épreuve.
- **SC-006**: L'image depuis le disque est soit produite, avec 100 % de ses différences avec la
  baserom classées, soit déclarée impossible avec ses raisons et les pistes restantes.
- **SC-007**: Une seconde reconstruction complète redonne des fichiers de symboles identiques.

## Assumptions

- Le CDI de l'Enhancement Pack et ses pistes extraites
  (`../pso-solo-enhancement/cdi-work/`) sont les seules sources disque disponibles. Il n'y a
  pas de GD-ROM vanilla.
- newserv (avec `decrypt-dcv2-executable`) est compilé localement. Le projet PAL n'est consulté
  que pour sa documentation : son code n'a pas de licence.
- `mwshc` 2.4 + wibo restent hors du dépôt (phase 2, `docs/11`). Les preuves ne versionnent que
  du source écrit par nous.
- Le pipeline et les conventions de la phase 2 (constitution v1.0.0, copies Ghidra par sous-agent,
  intégration par l'agent principal) sont reconduits.
