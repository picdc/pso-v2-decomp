---
description: "Tâches de la phase 2 — couverture de nommage et de typage"
---

# Tasks: Phase 2 — couverture de nommage et de typage

**Input**: `specs/001-naming-typing-coverage/` (plan, spec, research, data-model, contracts, quickstart)

**Tests** : la spec ne demande pas de TDD. La validation passe par les scripts `--validate` /
`check_*.py` prévus par le quickstart, inclus dans les tâches de chaque chantier.

**Conventions communes à toutes les tâches** :
- formats de fichiers : [contracts/symbol-files.md](contracts/symbol-files.md) ;
- documentation en français ;
- aucune modification de `build/ghidra` par un sous-agent : travail sur une copie
  `build/ghidra-usN` en `-readOnly` ;
- les sous-agents ne commitent pas ; l'agent principal commite à l'intégration.

## Phase 1: Setup

- [X] T001 Ajouter `tools/ghidra/decomp.sh` (décompile une liste d'adresses ; projet choisi par la
  variable `GHIDRA_PROJ`, défaut `build/ghidra` ; option `xrefs`), adapté de
  `../pso-solo-enhancement/scripts/ghidra/decomp.sh`
- [X] T002 [P] Écrire `tools/coverage.py` : lit `symbols/functions.csv` et les fichiers de
  symboles de la phase 2 s'ils existent ; affiche et ajoute à `symbols/coverage-history.csv`
  (`date,step,functions,named,named_bytes_pct,semantic,structural,vtables_named,typed`).
  « Structurel » = nom de la forme `<X>_vNN` ou `vt<ADDR>_…`

## Phase 2: Foundational (bloquant, agent principal)

**But** : un C décompilé avec constantes résolues et sans bruit FPSCR (research R1).

- [X] T003 Écrire `tools/memory_map.py` : génère `symbols/memory-map.csv`
  (`start,end,name,perms,note`, `end` exclusif, plages disjointes) à partir des bornes de
  `docs/02-memory-map.md`. Mode `--check` : signale tout mot de 4 octets qui varie entre les
  23 dumps dans une plage `r-x`/`r--`, et découpe la plage pour l'exclure
- [X] T004 Écrire `tools/ghidra/SetupMemory.java` (pré-script) : découpe le bloc unique selon
  `symbols/memory-map.csv` et applique les permissions ; fixe les registres `FPSCR_SZ=0` et
  `FPSCR_PR=0` sur les plages exécutables
- [X] T005 Brancher `SetupMemory.java` en premier pré-script dans `tools/rebuild.sh` ; ajouter
  `coverage.py` après l'export des fonctions
- [X] T006 Reconstruire (`tools/rebuild.sh`), vérifier sur `8C01E920` et `8C043774` (plus de
  `in_FPSCR_SZ` ni de `DAT_` dans le literal pool), mesurer la couverture, documenter dans
  `docs/02-memory-map.md` et `docs/journal.md`, renommer `TObjPlayer_init_from_chardata` en
  `TObjPlayer_ctor` dans `symbols/solo-enhancement-labels.txt` (correction R2), commiter

**Checkpoint** : `build/ghidra` à jour. Les sous-agents peuvent copier le projet.

## Phase 3: User Story 1 — Hiérarchie de classes et vtables nommées (P1) 🎯 MVP

**Goal** : un parent et, si possible, un nom pour chacune des 1 150 vtables.

**Independent Test** : `python3 tools/class_hierarchy.py --validate` → accord ≥ 95 % avec
`symbols/classes.csv`, 0 cycle, `n_slots(parent) ≤ n_slots(enfant)`.

- [X] T007 [US1] Étudier en lecture seule sur `build/ghidra-us1` comment le nom de classe
  arrive en `+0x00` (constructeur `TObjPlayer` `8C01E920`, parent `8C043774`, constructeur
  `TObject`). Consigner la règle dans `docs/05-class-hierarchy.md`
- [X] T008 [US1] Écrire `tools/class_hierarchy.py` : à partir de la baserom et de
  `symbols/vtables.csv` (colonne `installers`), identifier constructeurs et destructeurs ;
  déduire `parent_vtable` (chaîne des constructeurs : appel du parent puis installation de la
  vtable ; chaîne des destructeurs : réinstallation de la vtable parente) et `class` (règle de
  T007) ; écrire `symbols/class-hierarchy.csv`
  (`vtable,class,parent_vtable,status,ctor,dtor,provenance,confidence,note`, status ∈
  named|unnamed|root|orphan)
- [X] T009 [US1] Ajouter `--validate` à `tools/class_hierarchy.py` : accord avec
  `symbols/classes.csv`, absence de cycle, contrainte `n_slots(parent) ≤ n_slots(enfant)` ;
  afficher les désaccords
- [X] T010 [US1] Écrire `tools/ghidra/ApplyHierarchy.java` : relabelliser les vtables nommées,
  renommer les méthodes `vtXXXXXXXX_vNN` dont le propriétaire est désormais nommé (règles du
  contrat), nommer `Classe_ctor` / `Classe_dtor`, commentaire de plateau listant la chaîne
  d'héritage
- [X] T011 [US1] Rédiger `docs/05-class-hierarchy.md` : méthode, résultats chiffrés,
  désaccords, impasses, commandes de reproduction

**Checkpoint** : US1 livrable seule (intégration T024).

## Phase 4: User Story 2 — Noms sémantiques des méthodes communes (P2)

**Goal** : relier les méthodes des classes de pso-gc à leurs équivalents DC.

**Independent Test** : `python3 tools/pso_gc_match.py --sample 20 --seed 2026` → 20 noms, chacun
justifié ; tout nom `certain`/`probable` respecte la règle 2 du contrat.

- [X] T012 [P] [US2] Inventorier dans `../misc/pso-gc` (`include/pso/*.h`, `src/pso/*.cpp`) les
  classes, l'ordre des méthodes virtuelles, les méthodes non virtuelles, leurs constantes et
  chaînes caractéristiques et leurs appels ; produire une table de référence dans
  `docs/06-semantic-names.md`
- [X] T013 [US2] Écrire `tools/pso_gc_match.py` : retrouver les vtables DC de `TObject`,
  `TMainTask`, `TProtocol`, `TSocket`, `TTcpSocket` (par nom, via `symbols/classes.csv` /
  `symbols/vtables.csv`), appliquer les noms de slot ; pour les méthodes non virtuelles,
  rapprocher par graphe d'appels, constantes et chaînes (décompilation lue sur
  `build/ghidra-us2` via `tools/ghidra/decomp.sh`) ; écrire `symbols/method-names.csv`
  (`address,name,class,slot,provenance,confidence,note`) ; lister les méthodes non retrouvées ;
  option `--sample N --seed S`
- [X] T014 [US2] Propagation : une méthode héritée sans redéfinition prend le nom
  `<ClasseDéfinissante>_<méthode>`, avec `slot` renseigné, dans `symbols/method-names.csv`
  (se reposer sur `symbols/vtables.csv` maintenant, sur `symbols/class-hierarchy.csv` à
  l'itération T026)
- [X] T015 [US2] Écrire `tools/ghidra/ApplyMethodNames.java` (règles 1 à 4 du contrat)
- [X] T016 [US2] Compléter `docs/06-semantic-names.md` : méthode, couverture, liste des non
  retrouvées, impasses

## Phase 5: User Story 3 — Compilateur identifié (P3)

**Goal** : une conclusion argumentée GCC contre SHC.

**Independent Test** : chaque indice de `docs/07-compiler.md` se reproduit par la commande
citée.

- [X] T017 [P] [US3] Écrire `tools/compiler_fingerprint.py` : statistiques sur la baserom
  (game text `8C010000–8C26C140` contre SDK `8C34D000–8C41F000`) des prologues/épilogues
  (`sts.l pr`, `mov.l r14,@-r15`, `mov r15,r14`, `add #-N,r15`), des helpers de division et de
  décalage (motifs `__sdivsi3`/`__udivsi3`/`__ashlsi3` GCC contre `div1` en ligne SHC), de la
  position des literal pools, de l'alignement des débuts de fonction, de l'usage de
  `r14` comme frame pointer ; comparaison avec les fonctions SDK nommées (builds GNU connus)
- [X] T018 [US3] Examiner les conventions C++ : passage de `this` (`r4`), appels virtuels
  (`mov.l @(0x18,r4)` → offset → `jsr`), constructeurs et destructeurs (flag de suppression en
  `r5` ?), `new`/`delete` ; si les binutils SH sont installés, recompiler de petits motifs avec
  `sh-elf-as` pour comparer
- [X] T019 [US3] Rédiger `docs/07-compiler.md` : au moins 4 familles d'indices, chacune avec
  adresses d'exemple et commande de reproduction ; hypothèses rivales ; conclusion et
  confiance ; conséquences pour une décompilation matching

## Phase 6: User Story 4 — Types et signatures (P4)

**Goal** : handlers réseau, opcodes de quête et classes de base typés.

**Independent Test** : `python3 tools/check_types.py` → toutes les tailles conformes ; le C de
`sub6x27_handler` affiche `cmd->item_id`.

- [X] T020 [P] [US4] Écrire `symbols/types/base.h` (u8..u32, s8..s32, f32, déclarations
  anticipées) et `symbols/types/objects.h` (`TObject` d'après pso-gc ; `TObjPlayer` : champs
  connus — +0xBC8 `TPlyItem*`, etc., cf. `../pso-solo-enhancement/docs/` ; `TPlyItem` +0x1AC,
  `TItem*` +0xE8 id, +0x144 compteur XORé), avec `_pad` explicites
- [X] T021 [P] [US4] Écrire `symbols/types/commands.h` : structures DC v2 des commandes et des
  subcommands 6x extraites de `../pso-solo-enhancement/newserv/src/CommandFormats.hh`
  (variantes DC v2 uniquement ; différences documentées), plus `symbols/signatures.csv` pour
  `cmd_XX_handler`, `sub6xXX_handler` et `qop_*` (format du contrat, paramètres séparés par
  ` | `)
- [X] T022 [US4] Écrire `tools/check_types.py` : compile les en-têtes avec le `gcc` hôte
  (`-m32`, ou calcul des offsets si indisponible) et vérifie les tailles attendues (annotées
  `// size 0xNN` dans les en-têtes) ; écrire `tools/ghidra/ApplyTypes.java` (parse les en-têtes
  avec le parseur C de Ghidra, applique `symbols/signatures.csv`, type `this` des méthodes des
  classes connues)
- [X] T023 [US4] Rédiger `docs/08-types.md` : sources, choix, couverture, différences DC/v3

## Phase 7: Intégration et polish (agent principal)

- [X] T024 Intégrer US1 : brancher `ApplyHierarchy.java` dans `tools/rebuild.sh` (après
  `ApplyVtables`), reconstruire, valider (`--validate`), mesurer, mettre à jour
  `docs/journal.md`, commiter
- [X] T025 Intégrer US4, puis US2 (ordre : hiérarchie → noms pso-gc → types), reconstruire,
  mesurer, commit par chantier
- [X] T026 Itérer US2 avec `symbols/class-hierarchy.csv` (propagation T014), reconstruire,
  mesurer, commiter
- [X] T027 Intégrer US3 (`docs/07-compiler.md`, mise à jour de `docs/02-memory-map.md`
  §Compilateur et de `docs/00-tools.md`), commiter
- [X] T028 Vérifier le déterminisme (deux reconstructions, `git diff --stat symbols/` vide) ;
  mettre à jour `README.md` (état, documentation 05 à 08) ; bilan SC-001 à SC-007 dans
  `docs/journal.md` ; commiter

## Dependencies & Execution Order

- Setup (T001–T002) → Fondation (T003–T006) → **US1, US2, US3, US4 en parallèle** →
  intégration (T024–T028).
- US2 ne dépend pas de US1 pour sa première passe (noms de pso-gc via les vtables connues) ;
  l'itération T026 exploite la hiérarchie.
- US3 n'a besoin que de la baserom, et pourrait démarrer dès T001.
- US4 est indépendant (les en-têtes ne dépendent que des sources externes).

## Parallel Example

```text
Après T006, lancer 4 sous-agents :
  agent-us1 : T007 → T011    (copie build/ghidra-us1)
  agent-us2 : T012 → T016    (copie build/ghidra-us2)
  agent-us3 : T017 → T019    (baserom seule ; binutils SH si présents)
  agent-us4 : T020 → T023    (copie build/ghidra-us4)
L'agent principal intègre ensuite séquentiellement (T024 → T028).
```

## Implementation Strategy

- **MVP** : Fondation + US1. La fondation améliore à elle seule tout le C exporté, et US1
  attaque la plus grosse réserve de nommage.
- Livraison incrémentale : chaque chantier est intégré et mesuré séparément, avec un commit
  par chantier.
