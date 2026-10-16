# Feature Specification: Phase 2 — couverture de nommage et de typage

**Feature Branch**: `001-naming-typing-coverage`

**Created**: 2026-10-16

**Status**: Draft

**Input**: User description: "Phase 2 de la décompilation de PSO v2 DC : augmenter la couverture
de nommage et de typage au-delà des 36,8 % actuels, via quatre chantiers indépendants confiables à
des sous-agents en parallèle. (1) Hiérarchie de classes et nommage des ~1000 vtables anonymes […]
(2) Nommage sémantique des slots de vtable […] (3) Identification du compilateur […] (4) Typage
[…]. Chaque chantier produit des fichiers dans symbols/ avec provenance et confiance, un script de
réapplication Ghidra, et sa documentation. Mesure de couverture avant/après."

## Contexte

Point de départ (phase 1, `docs/journal.md`) : 16 298 fonctions, dont 6 002 nommées (36,8 %).
Parmi elles, 4 128 ont un nom *structurel* (`Classe_vNN`). On a 1 150 vtables, dont 149 rattachées
à une classe. Les « utilisateurs » de cette phase sont les personnes, humaines ou agents, qui
liront le C décompilé pour comprendre le jeu ou écrire des patchs : elles veulent un code où les
fonctions, les classes et les structures portent des noms fiables et dont l'origine est tracée.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Hiérarchie de classes et vtables nommées (Priority: P1)

Un lecteur ouvre une méthode virtuelle quelconque du jeu. Il voit à quelle classe elle
appartient (nom réel, plus seulement une adresse de vtable), quelle est la classe parente, et s'il
s'agit d'une redéfinition ou d'une méthode héritée.

**Why this priority**: ~1 000 vtables anonymes représentent la plus grosse réserve de nommage
restante. La hiérarchie conditionne aussi le chantier 2 (propager un nom de méthode aux classes
filles) et le chantier 4 (types d'objets).

**Independent Test**: régénérer le projet et compter les vtables rattachées à un nom de classe et
celles rattachées à un parent. Le chantier est réussi s'il augmente ces deux comptes sans
contredire les 149 appariements de la phase 1.

**Acceptance Scenarios**:

1. **Given** les 1 150 vtables de `symbols/vtables.csv`, **When** le chantier est terminé,
   **Then** chaque vtable a un parent (ou est marquée racine) avec provenance et confiance, et
   l'arbre ne contient aucun cycle.
2. **Given** une vtable nommée en phase 1 (ex. `TObjPlayer` en `8C26C83C`), **When** la nouvelle
   méthode de nommage s'applique, **Then** elle retrouve le même nom (validation croisée sur les
   149 vtables connues, avec un taux d'accord mesuré et publié).
3. **Given** une méthode héritée sans redéfinition, **When** on l'affiche, **Then** elle porte le
   nom de la classe la plus haute de la hiérarchie qui la définit.

---

### User Story 2 - Noms sémantiques des méthodes communes (Priority: P2)

Un lecteur voit `TObject_run_task` ou `TProtocol_handle_command` plutôt que `TObjPlayer_v05`
pour les méthodes dont la sémantique est connue d'une autre version du jeu.

**Why this priority**: transforme des noms structurels en noms qui disent ce que fait la
fonction. C'est le plus grand gain de lisibilité, mais il dépend en partie de la hiérarchie (P1).

**Independent Test**: pour chaque nom importé, la correspondance est justifiée (même slot, même
structure de code, mêmes appels). On vérifie à la main un échantillon de 20 noms, choisis
aléatoirement à partir d'une graine publiée.

**Acceptance Scenarios**:

1. **Given** les classes décompilées de pso-gc (`TObject`, `TMainTask`, `TProtocol`, `TSocket`,
   `TTcpSocket`, `THeap`, `TMenuList`), **When** le chantier est terminé, **Then** leurs
   méthodes virtuelles et non virtuelles ont leur équivalent DC identifié, ou sont explicitement
   listées comme non retrouvées.
2. **Given** une méthode renommée, **When** on consulte sa provenance, **Then** on trouve la
   source (pso-gc, BB…), l'élément correspondant et le niveau de confiance.

---

### User Story 3 - Compilateur identifié (Priority: P3)

Un mainteneur sait avec quel compilateur (et quelles options probables) le code du jeu a été
produit. Il peut ainsi décider en connaissance de cause si une décompilation *matching* est
envisageable.

**Why this priority**: c'est une décision structurante pour la suite du projet, mais elle
n'augmente pas directement la couverture.

**Independent Test**: un document présente chaque indice (empreinte, occurrence, adresse
d'exemple), les hypothèses rivales et une conclusion avec son niveau de confiance. Tout indice
est vérifiable dans l'image.

**Acceptance Scenarios**:

1. **Given** l'image de référence, **When** l'étude est terminée, **Then** au moins 4 familles
   d'indices indépendantes sont évaluées : prologue/épilogue, helpers arithmétiques, conventions
   d'appel C++/`this`, organisation des literal pools et alignements.
2. **Given** la conclusion, **When** un lecteur veut la vérifier, **Then** chaque indice cite au
   moins une adresse concrète et la commande qui le reproduit.

---

### User Story 4 - Types et signatures (Priority: P4)

Un lecteur ouvre un handler réseau (`sub6x27_handler`) ou une méthode de `TObjPlayer`. Les
accès mémoire s'affichent comme des champs nommés (`cmd->item_id`, `this->inventory`), plus comme
des décalages bruts.

**Why this priority**: c'est le plus gros gain de lisibilité du C produit, mais il touche des
fonctions déjà nommées. Il augmente donc peu la couverture de nommage.

**Independent Test**: pour un échantillon de handlers typés, le C produit référence des champs
nommés, et les tailles de structures correspondent aux tailles documentées par newserv.

**Acceptance Scenarios**:

1. **Given** les formats de commandes de newserv pour la version DC v2, **When** le chantier est
   terminé, **Then** les handlers `cmd_XX` et `sub6xXX` ont un type de paramètre structuré dont la
   taille correspond au format documenté.
2. **Given** les structures `TObject`, `TObjPlayer` (champs connus) et `TItem*`, **When** elles
   sont appliquées, **Then** les méthodes de ces classes reçoivent `this` typé.

### Edge Cases

- Une vtable n'a aucun constructeur identifiable (chargée seulement par un destructeur, ou
  classe abstraite) : on la rattache à son parent si possible, sinon on la marque « orpheline »
  avec la raison.
- Deux sources proposent deux noms différents pour la même fonction : on garde celui de plus
  haute confiance, et le conflit est consigné.
- Un nom proposé entre en collision avec un nom existant : on le désambiguïse de façon
  déterministe (suffixe d'adresse).
- Un format newserv n'a pas d'équivalent DC v2 (champ ajouté en v3/BB) : on documente la
  différence et on n'applique pas le type.
- Un sous-agent produit un résultat qui contredit une vérité de la phase 1 (nom `USER_DEFINED`) :
  le résultat est rejeté et la contradiction est documentée.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chaque chantier DOIT produire ses résultats sous forme de fichiers texte versionnés
  dans `symbols/`. Chaque entrée porte une adresse, une valeur (nom, type, parent…), une
  provenance et un niveau de confiance (`certain` / `probable` / `speculative`).
- **FR-002**: Chaque chantier DOIT fournir un moyen automatique de réappliquer ses résultats au
  projet d'analyse, intégré au pipeline de reconstruction complet (`tools/rebuild.sh`).
- **FR-003**: Les résultats DOIVENT être déterministes : deux exécutions sur la même entrée
  produisent des fichiers identiques.
- **FR-004**: Aucun nom établi (`USER_DEFINED` : notes newserv, RE manuel, signatures SDK) ne
  DOIT être écrasé.
- **FR-005**: Le chantier 1 DOIT produire, pour chaque vtable, son parent (ou « racine » /
  « orpheline ») et, quand il est retrouvé, son nom de classe. La méthode DOIT être validée
  sur les appariements connus de la phase 1.
- **FR-006**: Le chantier 2 DOIT relier chaque méthode des classes de pso-gc à son équivalent DC,
  ou la déclarer non retrouvée. Les noms obtenus DOIVENT être propagés aux classes filles qui
  héritent de la méthode sans la redéfinir.
- **FR-007**: Le chantier 3 DOIT livrer un document de conclusion avec les indices, les adresses
  d'exemple, les commandes de reproduction et la confiance.
- **FR-008**: Le chantier 4 DOIT livrer des définitions de structures et des signatures pour les
  handlers réseau, les opcodes de quête et les classes de base. Les tailles DOIVENT être vérifiées
  contre la documentation newserv.
- **FR-009**: La couverture DOIT être mesurée avant et après chaque chantier : fonctions nommées
  (nombre et % en octets), part des noms sémantiques par rapport aux noms structurels, vtables
  nommées, fonctions typées. Les mesures DOIVENT être publiées dans le journal.
- **FR-010**: Chaque chantier DOIT être documenté en français : méthode, résultats, impasses. On
  consolide dans un document numéroté et on retrace la chronologie dans `docs/journal.md`.
- **FR-011**: Les chantiers DOIVENT pouvoir être menés en parallèle sans conflit : chacun écrit
  dans ses propres fichiers, et un seul processus modifie le projet d'analyse partagé à la fois.

### Key Entities

- **Classe** : nom, vtable, parent, constructeurs, destructeur, provenance, confiance.
- **Vtable** : adresse, nombre de slots, classe, parent, installers.
- **Méthode** : adresse, classe propriétaire, slot (si virtuelle), nom sémantique, provenance,
  confiance.
- **Type** : nom, taille, champs (décalage, nom, type), source de référence.
- **Mesure de couverture** : date, étape, compteurs.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La part des fonctions nommées passe de 36,8 % à au moins 45 % (en nombre).
- **SC-002**: Au moins 50 % des 1 150 vtables sont rattachées à un nom de classe (contre 13 %),
  et au moins 90 % ont un parent ou un statut racine/orphelin documenté.
- **SC-003**: La méthode de nommage des classes retrouve le nom de phase 1 pour au moins 95 % des
  vtables déjà connues.
- **SC-004**: Au moins 300 méthodes passent d'un nom structurel à un nom sémantique.
- **SC-005**: Tous les handlers de commandes et de subcommands nommés (≈200) ont une signature
  typée, et au moins 80 % d'entre eux un paramètre de commande structuré.
- **SC-006**: La conclusion sur le compilateur s'appuie sur au moins 4 familles d'indices, chacun
  reproductible par une commande documentée.
- **SC-007**: Un lecteur qui ne connaît que la documentation peut reconstruire tout le projet et
  retrouver les mêmes chiffres de couverture, à l'unité près.

## Assumptions

- Le dump Ghidra du client BB (gitlab.psobb.io) n'est pas disponible localement. Le chantier 2
  s'appuie d'abord sur pso-gc, et sur BB seulement si la ressource est accessible. Son absence ne
  bloque pas la phase.
- Les dumps RAM existants (23) restent la seule source d'objets vivants. De nouveaux dumps sont
  un bonus, pas un prérequis.
- Les binutils SH et GDB multiarch sont en cours d'installation par l'utilisateur. Le chantier 3
  peut s'en servir s'ils sont disponibles, mais ne doit pas en dépendre.
- Les noms de classes viennent des chaînes `"T…"` présentes dans l'image (1 090 chaînes). On ne
  crée aucun nom de classe ex nihilo.
- Le C exporté reste une sortie non versionnée. Seuls les symboles, les scripts et la
  documentation sont versionnés (constitution, principe I).
