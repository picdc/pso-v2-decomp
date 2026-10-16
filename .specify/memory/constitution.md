# pso-v2-decomp Constitution

Projet de décompilation **non-matching documentée** de Phantasy Star Online Ver.2 Dreamcast,
version USA (code newserv `2OEF`).

## Core Principles

### I. Reproductibilité totale

Tout artefact dérivé du jeu (baserom, projet Ghidra, C exporté) DOIT pouvoir être régénéré
depuis les dumps RAM par `tools/rebuild.sh`, sans étape manuelle. Aucun octet propriétaire
(code ou données de SEGA) n'est versionné : ces artefacts vivent dans `build/` (gitignored).
Une connaissance qui n'existe que dans le projet Ghidra est perdue. Elle DOIT être exportée vers
`symbols/` (fichiers texte) et réappliquée par un script du pipeline.

*Raison* : le projet Ghidra est un cache. La source de vérité, ce sont les scripts et `symbols/`.

### II. Traçabilité des symboles

Chaque nom, type ou commentaire ajouté DOIT être tracé avec :
- sa **provenance** : `newserv`, `solo-enhancement`, `sdk-signature`, `vtable`, `pso-gc`,
  `bb`, `manual`, `heuristic:<script>` ;
- son **niveau de confiance** : `certain` (vérifié par le code ET un dump), `probable`
  (indice fort, une seule source), `speculative`.

Un nom structurel (`Classe_vNN`, `vt8C26xxxx_vNN`) décrit une position dans une vtable, pas un
comportement. Il ne DOIT pas être présenté comme un nom sémantique.

### III. Vérification empirique

Une hypothèse ne devient acquise (`certain`) qu'après vérification sur l'image et sur au moins
un dump RAM : valeur observée, objet vivant, ou exécution via l'émulateur P-code. Les résultats
chiffrés publiés (comptes, couverture) DOIVENT provenir d'un script ou d'un log, jamais d'une
estimation.

### IV. Respect des noms établis

Un script ne DOIT jamais écraser un nom `USER_DEFINED`, qui vient des notes newserv, des
sessions RE manuelles ou des signatures SDK. Pour un nom de plus faible confiance, un
remplacement exige une confiance supérieure ou égale, et l'ancien nom est consigné en
commentaire.

### V. Documentation exhaustive, impasses comprises

Toute démarche DOIT être documentée **en français** : ce qui a marché et ce qui a échoué, avec
la raison de l'échec. On consigne la chronologie dans `docs/journal.md`, puis on consolide les
résultats dans les documents numérotés `docs/NN-*.md`. Un lecteur futur, humain ou agent, DOIT
pouvoir refaire chaque étape à partir de la seule documentation.

### VI. Commits réguliers et atomiques

On commite après chaque étape cohérente : un outil et ses sorties, une amélioration de
couverture, une mise à jour de documentation. Un commit ne mélange pas deux chantiers. Le
message dit ce qui a changé et, pour les étapes d'analyse, l'effet mesuré (par exemple :
« +312 fonctions nommées »).

## Contraintes techniques

- Cible : SH-4 little-endian, image `8C000000–8C5DDC20` issue de `pso-ram.bin`
  (sha1 `3a01797301cbcefdb5b7d4c03ed677c96fbacecb`).
- Outils : Ghidra ≥ 12 headless (scripts Java dans `tools/ghidra/`), Python 3 + numpy
  (`tools/*.py`), binutils SH et GDB multiarch quand ils sont disponibles.
- Un projet Ghidra ne supporte **qu'un seul écrivain à la fois**. Les traitements parallèles
  DOIVENT ouvrir le projet en `-readOnly` ou travailler sur une copie. Les écritures dans
  `build/ghidra` passent par un seul agent, en séquence.
- Les sorties de scripts DOIVENT être déterministes : même entrée, même fichier, même ordre.

## Flux de travail et sous-agents

- Les chantiers indépendants peuvent être confiés en parallèle à des sous-agents. Chaque
  sous-agent reçoit un périmètre de fichiers disjoint (ses propres scripts, son propre fichier
  dans `symbols/`, sa propre section de documentation) pour éviter les conflits.
- Un sous-agent produit des **fichiers de symboles et de la documentation**, jamais des
  modifications directes et non scriptées du projet Ghidra.
- L'agent principal intègre les résultats, relance le pipeline, mesure la couverture avant et
  après, met à jour `docs/journal.md` et commite.

## Governance

Cette constitution prime sur toute autre pratique du dépôt. Toute modification passe par
`/speckit-constitution`, avec un rapport d'impact et un incrément de version :
- MAJOR : retrait ou redéfinition d'un principe ;
- MINOR : ajout d'un principe ou d'une section ;
- PATCH : clarification.

Chaque plan (`/speckit-plan`) DOIT vérifier sa conformité aux principes I à VI.

**Version**: 1.0.0 | **Ratified**: 2026-10-16 | **Last Amended**: 2026-10-16
