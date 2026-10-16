# Research — Phase 4

## R1. Bibliothèques du SDK disponibles (chantier 1)

**Constat** (listing de `Kochise/dreamcast-docs`, commit `58027aeb…`, sans téléchargement) :
- seul le Katana SDK **R10.1** (`INPUT/R10.1_000518`) est présent ;
- `Lib/` contient 69 bibliothèques Hitachi (`.lib`, format SYSROF) ;
- `Lib/Gnu/` contient les 69 mêmes bibliothèques en `.a` ELF ;
- `Lib/Mwerks/` contient les 69 mêmes bibliothèques **pour CodeWarrior** ;
- plus le runtime et MSL de CodeWarrior, déjà utilisés en phase 3.

Le dépôt contient aussi un « Dragon SDK » (Windows CE) et un « Visual 6 SDK », hors sujet.

**Decision** :
- comparer en priorité les variantes `Lib/Mwerks/` et `Lib/Gnu/`, puisque le jeu est compilé par
  CodeWarrior et que les signatures dc-re-ghidra (`.a` GNU) correspondaient déjà à 1 270
  fonctions ;
- lire `Lib/` (SYSROF) seulement si c'est nécessaire et faisable ;
- recherche par motif des fonctions de bibliothèque dans l'image, avec octets de relocation
  masqués, en réutilisant le lecteur ar/ELF de `tools/mw_compare.py` ;
- une correspondance unique et exacte donne un nom `certain` ;
- les bibliothèques restent dans `../misc/katana-sdk-r10.1/`, avec leurs sha256 documentés.

**Risque connu** : le jeu est lié avec des bibliothèques plus récentes (Shinobi 1.757, octobre
2000, contre R10.1 de mai 2000). Une partie des fonctions ne correspondra pas exactement. Elles
seront mesurées et documentées.

## R2. Layouts de classes (chantier 2)

**Decision** : on part des fabriques (phase 3 : taille d'allocation = `sizeof`) et de la
hiérarchie (phase 2). Les champs se déduisent :
1. des écritures du constructeur (offset, largeur, valeur initiale) ;
2. des accès typés des méthodes (largeur `mov.b/w/l`, `fmov`, signé ou non signé) ;
3. des dumps (valeurs vivantes, pointeurs vers des objets de vtable connue) ;
4. si possible, de preuves `mwshc`.

On tranche en priorité l'en-tête `TObject` (0x1C ou 0x20 ; `u16` en `+0x1E`, égal à la taille
d'allocation d'après la phase 3). Sortie : en-têtes `symbols/types/classes/*.h` générés, ou
`symbols/class-fields.csv` puis génération. Application via `ApplyTypes` (`this` typé).

## R3. Arborescence de sources (chantier 3)

**Decision** : un générateur Python lit l'export Ghidra (une fonction par bloc, déjà annotée
par adresse) et `symbols/*`, et écrit `build/src/` :
- `game/<Classe>.c` (classe propriétaire : préfixe de nom, hiérarchie, vtables) ;
- `game/modules/<plage>.c` pour le reste ;
- `sdk/<bibliothèque>.c` ;
- `runtime/MSLRuntimeDC.c` ;
- `include/*.h` (types + prototypes) ;
- `INDEX.md` et `index.csv` (nom, adresse, fichier, ligne).

Règle de placement déterministe et documentée.

## R4. Points ouverts (chantier 4)

Liste issue du journal et des docs :
1. contrôle [3] de `check_types` inopérant sur un export typé ;
2. 102 fonctions disparues entre l'export initial et la fondation ;
3. bornes erronées (`8C033490` au milieu de `all_parents_unqueued_for_destruction`, et
   d'autres signalées en phase 2/3) ;
4. 61 vtables sans constructeur ;
5. 7 vtables orphelines (probables faux positifs hors zone) ;
6. initialiseurs statiques (`__sinit_table` `8C28FB30`) sans fonctions Ghidra ;
7. 9 cibles de vtable où la création de fonction échoue ;
8. fonction de journal `FUN_8c03f2c4` (debug printf ?).

Chaque point reçoit un statut final dans `docs/19-open-points.md`. Les correctifs de bornes
passent par un fichier versionné (`symbols/function-bounds.csv`) appliqué avant l'analyse.

## R5. Organisation

Quatre sous-agents en parallèle, chacun sur sa copie `build/ghidra-p4-N`. Ordre d'intégration :
1. points ouverts (bornes, car ils changent le découpage) ;
2. SDK ;
3. layouts ;
4. arborescence.

Double reconstruction à la fin.
