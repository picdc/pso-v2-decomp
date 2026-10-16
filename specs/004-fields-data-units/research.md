# Research — Phase 5

## R1. Sources de noms de champs (chantier 1)

**Decision** : trois sources, dans cet ordre de confiance :
1. **Flot handler → objet** : un handler `sub6xXX`/`cmd_XX` typé (phase 2) qui charge
   `cmd->x` et l'écrit dans `obj + off` (objet obtenu via `player_array`/`get_player_by_id`
   ou un autre chemin typé) → le champ `off` de la classe de l'objet s'appelle `x`.
   Confiance `certain` si l'écriture est directe, `probable` si une conversion intervient. Le
   flot est analysé sur le code SH-4 (`tools/sh4feat.py`) ou sur la sortie de Ghidra.
2. **Structures newserv ↔ dumps** : les structures de personnage (`PlayerDispDataDCPCV3`, stats,
   inventaire, `PSOPlayerDataDCV2`…) existent dans le fichier personnage
   (`char_file_part1/2`, globales de la phase 3) **et** sont recopiées dans `TObjPlayer`. Un
   bloc de valeurs du fichier personnage retrouvé à un offset fixe de `TObjPlayer`, dans
   plusieurs dumps, donne les noms. Confiance `probable`, ou `certain` si au moins 2 dumps
   concordent et que le code fait la copie.
3. **Accesseurs nommés** : une méthode nommée sémantiquement (pso-gc, journal, SDK) qui lit ou
   écrit un seul champ donne un nom (`get_x`/`set_x` → `x`).

Les noms vont dans `symbols/field-names.csv`. `tools/class_layouts.py` les fusionne, pour
garder une seule source de vérité pour `classes.h` (FR-003).

## R2. Tables de données (chantier 2)

**Decision** : on part des formats newserv (`ItemParameterTable`, `LevelTable`,
`BattleParamsIndex`, `EnemyType`, tables de drops), en ne retenant que la variante DC v2. On
cherche dans l'image par motif, avec les valeurs connues des fichiers `system/` de newserv
(par exemple la table d'expérience par niveau, les stats de base). Sortie :
`symbols/data-tables.csv` et les types dans `symbols/types/data.h`, appliqués par un script
Ghidra (label + type de tableau).

## R3. Unités de traduction (chantier 3)

**Decision** : on combine des indices :
- ordre des chaînes et des `.rodata` référencées (le linker garde l'ordre des fichiers) ;
- partage de literal pools et de littéraux identiques ;
- regroupement des méthodes d'une même classe ;
- frontières des fonctions `static` ;
- ruptures d'alignement ;
- noms de fichiers dans les chaînes de debug.

Sortie : `symbols/translation-units.csv`, lu par `tools/gen_sources.py`.

## R4. Propagation contrôlée (chantier 4)

**Decision** : règles explicites. On n'accepte un nom qu'avec un appelant sémantique unique
et un rôle déterminable (globale ou champ nommé écrit, constante caractéristique, appel SDK
nommé). Chaque règle est évaluée sur un échantillon de 20 et désactivée sous 18/20. Sortie :
fusion dans `symbols/function-names.csv` via `tools/name_functions.py`, avec une provenance
`propagation:<règle>`.

## R5. Organisation

Quatre sous-agents en parallèle, sur des copies Ghidra prises **après** le point fixe de la
phase 4. Ordre d'intégration :
1. tables (données) ;
2. champs ;
3. propagation ;
4. unités de traduction (qui en dépendent).
