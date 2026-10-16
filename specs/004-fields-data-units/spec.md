# Feature Specification: Phase 5 — champs nommés, données typées, unités de traduction, propagation sémantique

**Feature Branch**: `004-fields-data-units`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Lance une phase 5 avec speckit et les sous-agents" — suite logique des
phases 1 à 4. Les chantiers sont choisis d'après les limites mesurées en fin de phase 4.

## Contexte

Fin de phase 4 (`phase4-integrated`) :
- 19 280 fonctions, dont 10 683 nommées (55,4 %) et 8 210 sémantiques ;
- SDK nommé à 83 % ;
- 1 110 classes avec layout, mais seulement **13 champs nommés sur 6 090** : les autres sont
  `f_XXXX` ;
- le code du jeu n'est rangé que par plage d'adresses pour environ 37 % ;
- les tables de données du jeu (paramètres d'items, ennemis, niveaux, zones…) ne sont ni
  nommées ni typées, alors que newserv en documente les formats.

Les lecteurs visés restent les mêmes : humains ou agents qui lisent le C décompilé ou écrivent
des patchs.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Champs de classes nommés (Priority: P1)

Un lecteur voit `this->hp`, `this->level`, `this->position.x` ou `this->inventory` au lieu de
`this->f_0334`.

**Why this priority**: la phase 4 a typé 47 000 accès `this->`, mais avec des noms d'offsets.
Nommer les champs les plus utilisés démultiplie la lisibilité de tout le code typé.

**Independent Test**: on compte les champs nommés et leurs occurrences dans l'export C. Un
échantillon aléatoire de 20 champs nommés est relu (≥ 18 cohérents).

**Acceptance Scenarios**:

1. **Given** un handler réseau qui copie un champ de commande typé dans un champ d'objet,
   **When** le chantier est terminé, **Then** le champ d'objet prend le nom du champ de
   commande (par exemple `G_SetKillerEntityID_6x89.killer_entity_id` → `TObjPlayer.killer_entity_id`).
2. **Given** les structures de personnage documentées par newserv (stats, inventaire, données
   d'affichage) et leurs copies dans les objets vivants des dumps, **When** une correspondance
   de valeurs est établie, **Then** les champs reçoivent les noms newserv, avec leur source.
3. **Given** un nom de champ proposé, **When** il est appliqué, **Then** il est hérité par
   toutes les classes dérivées et ne contredit aucun champ existant de confiance supérieure.

---

### User Story 2 - Tables de données typées (Priority: P2)

Un lecteur qui suit un accès à une table (paramètres d'armes, d'armures, d'ennemis, courbe
d'expérience, tables de zones ou de drops) voit un label et un type de structure, et non une
adresse brute.

**Why this priority**: ces données concentrent une grande part de la logique de jeu
(équilibrage, butin). Leur format est connu côté newserv, ce qui permet un gain rapide et
vérifiable.

**Independent Test**: chaque table typée a une taille et un nombre d'entrées vérifiés contre
l'image, avec des valeurs plausibles. On compte les tables et les références typées dans le C.

**Acceptance Scenarios**:

1. **Given** un format de table documenté par newserv, **When** la table est trouvée dans
   l'image, **Then** son label, son type et son nombre d'entrées sont posés, et au moins une
   valeur est vérifiée contre une source indépendante (fichier de données newserv, dump,
   documentation).
2. **Given** une table trouvée seulement par motif, sans source indépendante, **When** elle
   est retenue, **Then** sa confiance est au plus `probable`.

---

### User Story 3 - Unités de traduction reconstituées (Priority: P3)

Un lecteur parcourt une arborescence de sources où le code du jeu est regroupé en fichiers
plausibles (une unité de traduction d'origine par fichier), et non par plage d'adresses
arbitraire.

**Why this priority**: c'est l'aboutissement de l'arborescence de la phase 4. 37 % du code du
jeu n'est rangé que par adresse.

**Independent Test**: on mesure la part du code du jeu rangée par plage brute. Chaque frontière
d'unité est justifiée par des indices (ordre des données référencées, partage de literal pools
ou de chaînes, regroupement par classe, rupture d'alignement).

**Acceptance Scenarios**:

1. **Given** l'export et les symboles, **When** les frontières sont calculées, **Then** chaque
   unité a des bornes, un nom (classe dominante ou module) et la liste de ses indices.
2. **Given** l'arborescence régénérée, **When** on la vérifie, **Then** 100 % des fonctions
   restent placées une seule fois et l'index reste complet.

---

### User Story 4 - Propagation sémantique contrôlée (Priority: P4)

Un lecteur voit des noms descriptifs pour les fonctions auxiliaires appelées par une seule
fonction déjà nommée et bien comprise : handler, opcode de quête, méthode nommée.

**Why this priority**: c'est une réserve importante de fonctions anonymes, mais la qualité des
noms est plus difficile à garantir. Elle est donc encadrée par un échantillonnage strict.

**Independent Test**: on mesure la couverture avant et après. Un échantillon aléatoire de 20
nouveaux noms est relu (≥ 18 cohérents). Sinon, la règle fautive est retirée.

**Acceptance Scenarios**:

1. **Given** une fonction appelée par un seul appelant nommé sémantiquement, et dont le rôle
   est déterminable (champs ou globales touchés, constantes), **When** la règle s'applique,
   **Then** elle reçoit un nom dérivé de son appelant et de son rôle, avec la règle citée.
2. **Given** une règle dont l'échantillon passe sous 18/20, **When** elle est évaluée, **Then**
   elle est désactivée et documentée comme impasse.

### Edge Cases

- Un champ reçoit deux noms différents de deux sources : on garde la source de plus haute
  confiance, et le conflit est consigné.
- Une table a un format qui diffère entre DC v2 et les versions documentées par newserv : la
  différence est documentée, et la table n'est typée que si le format DC est établi.
- Une unité de traduction mélange plusieurs classes : elle porte le nom du module, avec la
  liste des classes.
- Une fonction auxiliaire est appelée par plusieurs fonctions nommées de sens différents : pas
  de nom propagé.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chaque chantier DOIT écrire ses résultats dans des fichiers texte versionnés de
  `symbols/`, avec provenance et confiance (contrats existants ou extension documentée).
- **FR-002**: Chaque chantier DOIT être branché dans le pipeline, et le pipeline DOIT converger
  vers un point fixe (au plus 3 passages), vérifié par comparaison des fichiers de symboles.
- **FR-003**: Les noms de champs DOIVENT être appliqués par le générateur de layouts (une seule
  source de vérité pour `classes.h`), pas par une modification manuelle.
- **FR-004**: Aucun nom de confiance supérieure ne DOIT être écrasé.
- **FR-005**: Chaque table de données DOIT avoir taille et nombre d'entrées vérifiés.
- **FR-006**: Les frontières d'unités de traduction DOIVENT être justifiées par des indices
  listés, et le générateur de sources DOIT rester déterministe et complet.
- **FR-007**: Toute règle de nommage par propagation DOIT être évaluée sur échantillon, et
  désactivée si elle n'atteint pas le seuil.
- **FR-008**: La couverture (fonctions, champs nommés, tables, rangement) DOIT être mesurée
  avant et après.
- **FR-009**: Chaque chantier DOIT être documenté en français, impasses comprises.

### Key Entities

- **FieldName** : classe, offset, nom, source (handler, structure newserv, dump), provenance,
  confiance.
- **DataTable** : adresse, nom, type d'entrée, nombre d'entrées, source du format, vérification.
- **TranslationUnit** : bornes, nom, classes ou modules contenus, indices.
- **PropagatedName** : adresse, nom, règle, appelant, confiance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Au moins **500 champs** nommés (contre 13), avec au moins **18/20** sur
  échantillon relu.
- **SC-002**: Au moins **30 tables** de données nommées et typées, chacune vérifiée.
- **SC-003**: La part du code du jeu rangée seulement par plage d'adresses passe sous **20 %**
  (contre environ 37 %).
- **SC-004**: La part totale de fonctions nommées dépasse **60 %** (contre 55,4 %), avec au
  moins **18/20** sur échantillon pour les nouveaux noms propagés.
- **SC-005**: Le pipeline atteint un point fixe en au plus 3 passages.

## Assumptions

- La fin de la phase 4 (point fixe, bilan) précède le démarrage des sous-agents de la
  phase 5, qui partent de copies Ghidra stables.
- newserv (`src/ItemParameterTable.*`, `LevelTable.*`, `BattleParamsIndex.*`,
  `EnemyType.*`, `PlayerSubordinates.hh`, `CommandFormats.hh`) et ses fichiers de données
  (`system/`) sont les sources de formats et de valeurs. newserv décrit souvent des formats
  GC ou BB : la version DC v2 doit être vérifiée.
- Les conventions des phases 2 à 4 sont reconduites : copies Ghidra par sous-agent,
  intégration par l'agent principal, commits à chemins explicites, push après chaque
  chantier intégré.
