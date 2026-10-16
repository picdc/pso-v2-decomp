# Research — Phase 2

## R1. Qualité de la décompilation : mode FPU et constantes non résolues

**Constat** (décompilation de `8C01E920` et `8C043774`, 2026-10-16) :
- des branches `if (in_FPSCR_SZ == '\0') … else …` à chaque accès flottant : Ghidra ne connaît
  pas l'état des bits `FPSCR.SZ`/`FPSCR.PR` à l'entrée des fonctions ;
- des valeurs du literal pool apparaissent en `DAT_8c01ec1c` au lieu de `0x3b0`, et les appels en
  `(*(code *)PTR_FUN_8c01ec14)(…)` au lieu de `FUN_8c043774(…)` : toute l'image est un seul bloc
  mémoire **inscriptible**, donc le décompilateur ne peut pas supposer ces mots constants.

**Decision** : ajouter une étape de fondation avant les chantiers.
1. Découper la mémoire en blocs avec permissions, d'après une carte versionnée
   (`symbols/memory-map.csv`). Code et vtables en lecture seule ; `.data`/`.bss` en lecture-écriture.
2. Fixer `FPSCR_SZ = 0` et `FPSCR_PR = 0` (valeur par défaut du pspec : `FPSCR = 0x40001`, soit
   SZ = 0 et PR = 0) sur toutes les plages de code, avant l'auto-analyse. Les instructions
   `fschg`/`frchg` restent modélisées par le p-code.
3. Garde-fou empirique : tout mot qui varie entre les 23 dumps dans une plage déclarée en
   lecture seule est une donnée modifiable. Le script le signale et le découpage l'exclut. Sinon,
   le décompilateur « figerait » une variable.

**Rationale** : un gain de lisibilité transverse à tous les chantiers. C'est aussi un prérequis
pour que les sous-agents lisent du C exploitable (constantes, appels directs).

**Alternatives considered** : `DreamcastRE.java` prétend marquer les données référencées comme
constantes, mais cela n'a visiblement pas suffi ici (`DAT_` persistants). Marquer chaque littéral
comme `constant` donnée par donnée est possible, mais le découpage par blocs est plus simple et
plus robuste.

## R2. Origine du nom de classe (chantier 1)

**Constat** : `8C01E920`, nommée `TObjPlayer_init_from_chardata` par une session précédente, est
en réalité le **constructeur** de `TObjPlayer` : il appelle le constructeur parent `8C043774`,
puis installe `vtable_TObjPlayer` en `+0x18`. `8C043774` fait de même avec `vt8C26D23C` et appelle
son propre parent. Le nom de classe n'apparaît pas dans les premières instructions.

**Decision** : le chantier 1 a la charge de localiser l'écriture de `+0x00` (fin du constructeur,
constructeur `TObject`, ou appelant) et d'en tirer une règle générale. La chaîne des
constructeurs (appel du parent, puis installation de la vtable) donne directement l'arbre
d'héritage, en complément des destructeurs.

**Alternatives considered** : se contenter des dumps. Rejeté : ils ne couvrent que 185 classes.

## R3. Sources de noms sémantiques (chantier 2)

**Decision** : pso-gc (`../misc/pso-gc`) est la source principale. Elle décompile `TObject`,
`TMainTask`, `TProtocol`, `TSocket`, `TTcpSocket`, `THeap` et `TMenuList`, et ses en-têtes donnent
l'ordre des méthodes virtuelles. Le dump Ghidra du client BB n'est pas disponible localement
(`newserv/notes/psobb/` ne contient que des ressources) : on le traite comme un bonus.

**Rationale** : on rapproche les méthodes par la position dans la vtable (même hiérarchie), les
constantes partagées, les chaînes et le graphe d'appels.

## R4. Représentation des types (chantier 4)

**Decision** : les types sont écrits en en-têtes C dans `symbols/types/*.h` et appliqués par un
script Ghidra qui les analyse avec le parseur C intégré, puis assigne les signatures depuis
`symbols/signatures.csv`. Source des formats : `newserv/src/CommandFormats.hh` (7 146 lignes), en
ne retenant que les variantes DC v2.

**Alternatives considered** : des archives `.gdt`, rejetées car binaires et non relisibles en
diff (constitution, principe I). Saisir les types dans la GUI : contraire à la reproductibilité.

## R5. Parallélisme et projet Ghidra

**Decision** : un projet Ghidra n'accepte qu'un ouvreur à la fois. Chaque sous-agent travaille
sur **sa propre copie** (`build/ghidra-<chantier>/`, 115 Mo, copiée depuis `build/ghidra` après
la fondation) en `-readOnly`. Il ne produit que des fichiers dans `symbols/`, `tools/` et `docs/`.
L'agent principal réapplique ensuite le tout dans `build/ghidra` via le pipeline.

## R6. Traçabilité

**Decision** : chaque fichier de symboles produit dans cette phase porte des colonnes
`provenance` et `confidence` (cf. [contracts](contracts/symbol-files.md)). Les fichiers de la
phase 1 (`newserv-labels.txt`, `solo-enhancement-labels.txt`) sont conservés tels quels. Leur
provenance est implicite (le nom du fichier) et leur confiance vaut `certain` par convention.
