# Research — Phase 6

## R1. Recompilation à l'identique à grande échelle (chantier 1)

**Decision** : on étend la suite de preuves existante (`tests/mwshc/`, `tools/mw_compare.py`,
`tools/run_proofs.sh`) plutôt que de créer un second système. Les cibles sont classées par un
outil (`tools/match_candidates.py`) : fonctions du jeu de petite taille (≤ 0x80 octets en
priorité), classe et types connus, pas de flottant complexe, appelants/appelés nommés. Les
sources sont regroupées **par classe** (`tests/mwshc/<classe>.cpp`) ; les déclarations
communes (TObject, en-têtes de classes minimales) vont dans un en-tête partagé
`tests/mwshc/include/` pour éviter de les répéter.

- La part décompilée est mesurée en octets (somme des tailles des fonctions recompilées /
  octets du code du jeu) et en nombre ; `coverage.py` reçoit deux colonnes.
- `symbols/proofs.csv` reste la liste des hypothèses confirmées ; une colonne n'est pas
  ajoutée, le nombre de fonctions se lit dans la sortie de `run_proofs.sh`.

**Alternatives** : un répertoire `src/` séparé « matching » — rejeté pour cette phase : la
suite de preuves fait déjà la compilation, la comparaison et le masquage des relocations.
**Impasse connue** : `mwshc` 2.4 Engineering Build peut différer légèrement du build exact
utilisé par SEGA (ordonnancement) ; tout écart non résolu est consigné.

## R2. Nommage par analyse (chantier 2)

**Decision** : un sous-agent lit, par ordre de nombre d'appels décroissant, les fonctions
anonymes du jeu (export `build/decomp`, désassemblage SH-4, appelants, chaînes, appels SDK,
champs nommés). Il écrit `symbols/analysis-names.csv`. `tools/name_functions.py` fusionne ce
fichier : un nom par analyse remplace un nom généré de confiance inférieure ou égale
(`X_update_<ADDR>`, propagation, structurel), jamais un nom `certain` d'une autre source ni
un nom de méthode pso-gc ou SDK. La propagation existante repart de ces noms (point fixe).

Confiance : `probable` par défaut ; `certain` seulement si la fonction est prouvée par
recompilation ou si une chaîne de debug donne le nom. `possible` n'est pas appliqué.

**Contrôle** : échantillon de 20 relu par l'agent principal (graine 2026), sur le code.

## R3. Rôles des champs (chantier 3)

**Decision** : même méthode que R2, appliquée aux champs : classement par nombre d'accès dans
l'export, lecture des lectures/écritures, nom de rôle. Fichier `symbols/analysis-fields.csv`
fusionné par `tools/field_names.py` avec priorité sur `pointee-type` et sur les noms
numérotés ; `class_layouts.py` reste l'unique générateur de `classes.h`.

## R4. Globales (chantier 4)

**Decision** : classement des adresses `.data`/`.bss` par nombre de fonctions qui les
chargent (pools littéraux), lecture des usages, typage avec les types existants ; contrôle par
`tools/check_globals.py` sur les 23 dumps. Les pointeurs vers `ItemPMT` et `BattleParam`
(8C480E00, 8C47A668, 8C4E9128, 8C47FC00 candidats) sont vérifiés en suivant le pointeur dans
les dumps et en comparant au format newserv. Sortie : `symbols/globals.csv` (+ types dans
`symbols/types/globals.h`).
