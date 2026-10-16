# 19 — Points ouverts soldés (phase 4, chantier 4)

_Mis à jour le 2026-10-16 (phase 7 : §8). Tâches T012 à T015 de `specs/003-sdk-classes-sources/tasks.md`
(US4, FR-008, SC-005)._

Ce chantier reprend toutes les dettes laissées ouvertes par les phases 1 à 3 : le journal et les
documents numérotés. Chacune reçoit un statut final : `fixed` (corrigée ou expliquée, avec sa
preuve) ou `wontfix` (abandonnée, avec sa raison). Il livre :

| Fichier | Rôle |
|---|---|
| `tools/check_types.py` | contrôle [3] réécrit : accès aux champs lus directement dans le code DC |
| `tools/function_bounds.py` | produit et vérifie `symbols/function-bounds.csv`, mesure l'effet des bornes |
| `symbols/function-bounds.csv` | 1 666 bornes corrigées : 1 629 `create`, 29 `split`, 8 `delete` |
| `tools/ghidra/ApplyBounds.java` | applique le CSV : pré-script (`create`/`split`) et post-script (`delete`) |

Tous les chiffres viennent de `check_types.py`, de `function_bounds.py` (`--check`,
`--compare`, `--explain-lost`), des journaux des scripts Ghidra (`ApplyBounds(pre|post)`,
`ApplyVtables`, `ApplyHierarchy`, `ApplyMethodNames`, `ExportFunctions`) ou des commandes du §7.

## 1. Tableau des points ouverts

Origine : `J` = `docs/journal.md`, `R4` = `specs/003-*/research.md` R4, sinon le document
numéroté. « Nouveau » désigne un point découvert pendant ce chantier.

| # | Point | Origine | Statut | Preuve ou raison |
|---|---|---|---|---|
| 1 | Contrôle [3] de `check_types.py` inopérant (0 handler) depuis que `build/decomp` est typé | J (phase 3, US3), R4.1, 08 | fixed | §2 : analyse directe du binaire, 27/55 `cmd` et 126/146 `sub6x` vus, 0 erreur ; 3 lectures au-delà, toutes des listes de longueur variable |
| 2 | 102 fonctions perdues à la fondation, « hypothèse non vérifiée » | 02, R4.2 | fixed | §3.1 : 101 perdues dès l'auto-analyse ; 100 sont des cibles de littéraux de pool, 1 sans référence. 60 recréées par `function-bounds.csv`, 40 déjà par `ApplyFunctionNames`/`ApplyHierarchy` |
| 3 | `8C033490` : faux début au milieu de `all_parents_unqueued_for_destruction` | 06, R4.3 | fixed | `delete` ; la fonction `8C03347C` fait 28 octets et se décompile en une seule boucle (§3.3) |
| 4 | `8C0C310A` : faux début ≡ 2 mod 4 dans le cœur | 07 | fixed | même motif (rotation de boucle) ; 8 faux débuts supprimés au total (§3.3) |
| 5 | 9 cibles de vtable où `createFunction` échoue | 06, R4.7 | fixed | 10 cibles en fait (dont `8C1297B8`) ; `ApplyMethodNames` : « 9 creation de fonction impossible » → 0 |
| 6 | 12 adresses ctor/dtor non créables (« 19 pas de fonction ») | 05 | fixed | `ApplyHierarchy` : 19 « pas de fonction » → 0 |
| 7 | 41 initialiseurs statiques de `__sinit_table` (`8C28FB30`) sans fonction | 07, 13, R4.6 | fixed | 41 lignes `create` ; les 41 existent dans l'export, `8C28D390` passe de 1 à 12 octets |
| 8 | `__register_global_object` (`8C18E880`) absent | 07 | fixed | déjà réglé en phase 3 (label `compiler-runtime-labels.txt`, présent dans `functions.csv`) |
| 9 | 61 vtables sans constructeur | 05, R4.4 | wontfix | §4.1 : 40 classes jamais construites (code mort), 12 bases dont le ctor est toujours inliné, 1 ctor dans un initialiseur statique, 1 dtor non créé (réglé par le point 5), 7 orphelines (point 10). Aucun ctor autonome n'existe dans l'image |
| 10 | 7 vtables orphelines | 05, R4.5 | wontfix | §4.2 : faux positifs de `find_vtables.py`, tables de pointeurs de fonctions C (SDK, îlots SHC) |
| 11 | `FUN_8c03f2c4`, printf de debug ? | 12, R4.8 | fixed | §5 : corps `rts; nop`, 71 appels depuis 35 fonctions, 31 passent un message d'erreur au format printf. Nom proposé `debug_printf` (à intégrer, fichier hors chantier) |
| 12 | `TPlyInventory_init30` posé en `8C28DB2E`, 6 octets après le vrai début `8C28DB28` | nouveau | fixed | entrée `8C28FB30[30]` de `__sinit_table` ; avec les bornes, le label crée une fonction imbriquée de 82 octets dans `8C28DB28`, réduite à 6 octets ; correction de `symbols/solo-enhancement-labels.txt` à faire (fichier hors chantier) |
| 13 | Code des initialiseurs (`8C28D390–8C28FB22`) dans le bloc `game_data` `rw-` | nouveau | fixed | les fonctions sont créées malgré tout ; découpage `r-x` proposé pour `memory_map.py` (hors chantier) |
| 14 | Fonctions perdues ou absorbées selon l'ordre de l'analyse (`undefined8` sur les flottants chargés par `mova`) | nouveau | fixed | §3.4 : les adresses vues perdues sont dans le CSV ; convergence mesurée |
| 15 | ~600 débuts de fonctions SDK (prologue après `rts`) jamais créés | nouveau | fixed | §3.2 et §3.4 : règle `prologue` étendue au SDK ; +259 noms SDK posés par `DreamcastRE` |
| 16 | `DecompileAt.java` sans `DecompileOptions` | 08 | fixed | corrigé en phase 2 (J) |
| 17 | `player_array`, `local_slot` non typés | 08 | fixed | typés en phase 3 (`symbols/globals.csv`) |
| 18 | `8C122B3C`, `free` du tas, « à nommer » | 07 | fixed | `THeap_heap_free` dans `functions.csv` |
| 19 | Noms de runtime `probable` (`__mw_sdiv`…) | 07 | fixed | phase 3 : 44 fonctions identiques à `MSLRuntimeDC.LIB`, renommées `_l_divs`… (J) |
| 20 | `decrypt-dcv2-executable` sur `2_DP.BIN` : « piste ouverte » | J | fixed | phase 3 : l'exécutable est `DP_ADDRESS.JPN` (15) |
| 21 | 120 mots de `sdk_text` qui sont des variables | 15 | fixed | phase 3 : 51 blocs `rw-` dans `memory-map.csv` (garde-fou de l'image disque) |
| 22 | Fin des données initialisées `8C419060` et non `8C418C84` | 15 | wontfix | sans effet : `8C418C84–8C5DDC20` est déjà un seul bloc `rw-` |
| 23 | Risque résiduel : variable constante dans une plage `r-x` | 02 | fixed | couvert par le garde-fou de l'image disque (point 21) |
| 24 | Intégration de `name_functions.py` dans `rebuild.sh` | 12 | fixed | présente dans `tools/rebuild.sh` |
| 25 | Acquisition et vérification de `mwshc` (« à décider par l'utilisateur ») | 09 | fixed | décision prise, `mwshc` vérifié (11, 14) |
| 26 | Comparer `MSLRuntimeDC.LIB` au runtime du jeu | 11 | fixed | 44 fonctions identiques (14) |
| 27 | Linker `mwldshx.exe` non utilisé | 11 | wontfix | inutile pour une décompilation non-matching |
| 28 | Tailles des structures « ouvertes » (`TPlyItem`, `TItemList`, `TItem`, `TItemObj`, `TProtocol`) | 08 | wontfix | relève du chantier 2 de la phase 4 (layouts, 17) |
| 29 | Champs `[speculative]` d'`objects.h` (`flags_e8`…) | 08 | wontfix | idem, chantier 2 |
| 30 | `TObject` + 0x1E = taille d'allocation, en-tête de 0x20 octets ? | J, 13 | wontfix | idem, chantier 2 (`tests/mwshc/tobject_size.cpp`) |
| 31 | 7 globales sans type unique | 13 | wontfix | règle de la spec : usage incompatible, pas de type |
| 32 | Pointeurs vers des blocs non objets, entiers sans sémantique, `8C477920` | 13 | wontfix | aucune source de nom ni de longueur |
| 33 | `global_obj1`/`global_obj2` de `TMainTask` | 13 | wontfix | rien ne dit lequel est lequel |
| 34 | `difficulty`, `is_in_quest`… à 0 dans les 23 dumps | 13 | wontfix | aucun dump en quête ni hors Normal |
| 35 | `g_TObjBase_name` (`8C2EEEB8`) que rien ne charge | 05 | wontfix | vérifié : aucun littéral de code (cœur, SDK, initialiseurs) ni pointeur de données ne vaut `8C2EEEB8` ; global mort |
| 36 | `TProtocol_wait_send_drain` = `TTcpSocket::test_connection` | 06 | wontfix | nom `USER_DEFINED`, règle IV de la constitution ; nom pso-gc en commentaire |
| 37 | Surcharges `SndAction` départagées par le nombre de paramètres | 06 | wontfix | aucune autre source |
| 38 | Méthodes vides sans appelant caractéristique | 06 | wontfix | indiscernables parmi les `rts; nop` (751 dans le code du jeu) |
| 39 | Noms partagés (`ADXF_Open` ×4…) | 12 | wontfix | restent `speculative` |
| 40 | Table des comptoirs `8C3176C0` | 12 | wontfix | rôle des accesseurs non établi |
| 41 | `-O3` contre `-O4` | 14 | wontfix | aucune différence sur les 20 preuves |
| 42 | Prédicat `movt ; tst ; bt` non reproduit | 14 | wontfix | écriture d'origine inconnue, hors de ce chantier |
| 43 | SHC 6.x/7.x non exclu formellement | 07 | wontfix | aucun binaire disponible |
| 44 | Division Hitachi `8C12BE80…` sans correspondance CRC | 07 | wontfix | relève du chantier 1 (SDK exact, 16) |
| 45 | Contrôle [2] des registres : minorant | 08 | wontfix | limite de méthode (balayage linéaire), documentée |
| 46 | Copie `build/ghidra-us1` qui décompile les pools en `PTR_FUN_…` | 05 | wontfix | copie de travail obsolète, sans effet sur le pipeline |
| 47 | Unités de traduction | 07 | wontfix | relève du chantier 3 (arborescence, 18) |

## 2. Contrôle [3] de `check_types.py`

**Problème.** Le contrôle relisait l'export C (`build/decomp/*.c`) et cherchait les motifs
`*(type *)(param_1 + off)`. Depuis qu'`ApplyTypes` type les handlers, ces accès s'écrivent
`cmd->champ` : le contrôle comptait 0 handler, sans le signaler.

**Correction.** Le contrôle lit maintenant le code DC lui-même (`build/baserom.bin`). Il ne
dépend plus d'aucun export Ghidra. Pour chaque handler typé (`sub6x*` : pointeur en `r4`,
`cmd_*` : pointeur en `r5`), un balayage linéaire part de l'entrée et s'arrête au début de la
fonction suivante (étendue de `tools/sh4feat.py`). Les mots de pool sont sautés. Le pointeur est
suivi dans les registres :
- copies `mov Rm,Rn` et `add #imm,Rn` ;
- `add Rm,Rn` quand l'autre registre contient une constante connue ;
- post-incréments ;
- `@(R0,Rn)` quand `R0` est connu ;
- `jsr`/`bsr` détruisent `r0..r7` après leur slot de délai.

Chaque lecture ou écriture `mov.{b,w,l}`/`fmov.s` relative au pointeur donne un (décalage,
largeur), comparé à la taille de la structure. Comme le contrôle [2], c'est un minorant : les
branchements ne sont pas suivis.

**Résultat** (`python3 tools/check_types.py`, 7 s, déterministe) :

```
[3] acces cmd  : 27/55 handlers accedent a des champs du pointeur de commande (code DC); 27 entierement dans la structure, 0 avec des acces au-dela (longueur variable ou mauvais format)
[3] acces sub6x: 126/146 handlers accedent a des champs du pointeur de commande (code DC); 123 entierement dans la structure, 3 avec des acces au-dela (longueur variable ou mauvais format)
    au-dela: 8C1EB4B8 sub6x46_handler (G_AttackFinished_Header_6x46, 0x8 octets): +0x8 +0xc
    au-dela: 8C1EC938 sub6x47_handler (G_CastTechnique_Header_6x47, 0x8 octets): +0x8 +0xa
    au-dela: 8C1ED880 sub6x49_handler (G_ExecutePhotonBlast_Header_6x49, 0xC octets): +0xc +0xe
check_types: OK (0 erreurs)
```

La version d'avant le typage voyait 25 `cmd` et 122 `sub6x` (relevé de `docs/08`). La nouvelle en
voit davantage, car elle suit les copies de registres. Les trois accès au-delà ne sont pas des
erreurs. newserv déclare ces trois structures comme des en-têtes (`*_Header_*`), suivis de
« Up to 10 TargetEntries » (`CommandFormats.hh`) : la lecture `+0x8`/`+0xC` est la première
entrée de la liste. Validation ponctuelle : pour `sub6x0A_handler`, les accès trouvés
(+2/2, +4/2, +6/2, +8/4) correspondent exactement aux champs que le C typé lit (`header`,
`enemy_index`, `total_damage`, `game_flags`).

Le contrôle reste informatif. Une lecture au-delà d'une structure à taille fixe serait le signe
d'un mauvais format. On peut la rendre bloquante quand toutes les structures à liste porteront
une annotation de longueur variable.

## 3. Bornes de fonctions

### 3.1 Les 102 fonctions perdues à la fondation

On a réimporté la baserom avec le pipeline actuel, sans bornes (copie `build/p4-4-import-base`,
mêmes pré-scripts que `rebuild.sh`), puis comparé l'export de l'auto-analyse à celui de la
phase 1 :

```
$ python3 tools/function_bounds.py --explain-lost build/functions-00-autoanalysis.csv build/p4-4-import-base/functions-step3.csv
avant 12338, apres 12250, perdues 101, gagnees 13
  litteral de pool   hors CSV                     40
  litteral de pool   pointeur de pool             60
  sans reference     hors CSV                     1
  sans reference: 8C1F55D4
```

L'hypothèse de `docs/02` est **vérifiée**. Les 101 fonctions perdues sont toutes dans
`game_text`. 100 d'entre elles ne sont atteintes que par un littéral de pool : callbacks
passés en argument (constructeurs et destructeurs d'éléments de `__construct_array`, points
d'entrée de tâches) ou appels `jsr @Rn` dont l'adresse vient d'un pool. Avant la fondation, tout
était `rwx`, et l'auto-analyse transformait ces mots de pool en pointeurs (`PTR_FUN_…`), puis
créait une fonction à leur cible. Avec des pools en lecture seule, les constantes sont repliées
et cette création n'a plus lieu. Sur l'export complet (après vtables et SDK), 40 de ces 100
sont recréées par des étapes ultérieures : 21 par `ApplyFunctionNames` (tables de création) et
19 par `ApplyHierarchy` (constructeurs). La comparaison `functions-01-vtables-sdk.csv` →
export de référence de l'étape 4 ne laisse que 61 pertes : les 60 de la règle `pool` et
`8C1F55D4`.

Le 102 du journal est un solde net (16 298 → 16 196). Les 13 fonctions gagnées par
l'auto-analyse viennent pour 12 d'entre elles des labels ajoutés depuis (`USER_DEFINED`).

`8C1F55D4` (feuille de 30 octets, après un pool) n'a aucune référence statique : ni littéral de
code, ni `bsr`, ni pointeur de données. On la laisse (`wontfix`) : probablement du code mort,
que l'ancienne analyse avait trouvé par recherche de motifs.

### 3.2 Les règles de `tools/function_bounds.py`

Le script travaille sur `build/baserom.bin`. L'export Ghidra ne lui sert qu'à savoir quels
débuts manquent, et si l'adresse tombe dans le corps d'une autre fonction (`split`) ou non
(`create`). Les pools sont repérés par le même balayage avant que `class_hierarchy.py`
(cibles des `mov.l`/`mov.w`/`mova` relatifs au PC). Une adresse « suit une fin » si, pools et
remplissage sautés, elle est précédée de `rts`, `jmp`, `bra`, `braf` ou `rte` et de son slot de
délai.

| Règle | Action | Confiance | Critère |
|---|---|---|---|
| `sinit` | create | certain | les 41 entrées de `__sinit_table` (`8C28FB30`, terminée par 0) |
| `vtable` | create | certain | pointeur de méthode de `symbols/vtables.csv` qui n'est pas un début |
| `hierarchy` | create | probable | ctor/dtor de `symbols/class-hierarchy.csv` qui n'est pas un début |
| `pool` | create/split | probable | littéral de `game_text` pointant dans `game_text`, utilisé par `jsr`/`jmp` ou passé en argument, aligné sur 4, pas un littéral lui-même, qui suit une fin ; un `jmp` interne à sa propre fonction est ignoré ; dans un corps existant, seul un vrai prologue justifie un `split` |
| `prologue` | create/split | probable | prologue strict (`sts.l pr,@-r15`, `mov.l r8..r14,@-r15`, `add #-n,r15`) juste après `rts` + slot (+ pool, remplissage), dans `game_text` et `sdk_text` |
| `appel` | create | probable | cible d'un `bsr` ou d'un `jsr` via littéral, dans `game_text` ou `sdk_text`, qui suit une fin |
| `manuel` | create/split | certain | 4 entrées SDK qu'aucune règle ne voit (entrée secondaire de `_quick_strcpy1`, feuilles `_UDP_SetASR`/`_IP_SetASR` atteintes par une table, prologue après un `bra` terminal) |
| `thunk` | delete | probable | début atteint par le `bra` qui ouvre la fonction précédente, sans autre référence, et qui ne suit pas une fin (§3.3) |

Alignement : 4 octets dans le cœur Metrowerks (`8C010000–8C1F3000`, `8C240000–8C26C140`,
`docs/07`), 2 ailleurs (îlots SHC et SDK).

Le CSV est **cumulatif** : une ligne existante est conservée, et une nouvelle exécution
n'ajoute que les débuts qui manquent encore dans l'export donné (`--functions`). Une fois que
Ghidra a ces débuts, le fichier ne bouge plus. `--check` revérifie chaque ligne sur l'image,
sans Ghidra (action connue, adresse paire et hors pool, présence dans `__sinit_table`, prologue
après `rts`, non-continuité, alignement). Il sort à 0 sur le fichier livré.

Contenu livré (`python3 tools/function_bounds.py --check`) :

```
function-bounds.csv: 1666 lignes (create=1629, delete=8, split=29)
  appel      create    12
  hierarchy  create     2
  manuel     create     5
  manuel     split      1
  pool       create   389
  prologue   create  1168
  prologue   split     28
  sinit      create    41
  thunk      delete     8
  vtable     create    12
function_bounds --check: OK (0 erreurs)
```

Les règles `prologue` et `appel` comptent 595 débuts du SDK (prologue après `rts`) et des
cibles d'appel dans les îlots SHC du code du jeu (`8C1F3000–8C240000`, alignés sur 2), que
l'analyse n'avait jamais atteints.

Échantillon relu au désassemblage (`sh-elf-objdump`) : 6 lignes `pool` et 6 lignes `prologue`
tirées au hasard (`random.seed(19)`). Toutes sont de vrais débuts. Exemples :
- `8C1B87C0` sauvegarde `r14..r11` et `pr` ;
- `8C0988E0` est un callback qui commence par charger une globale ;
- `8C23C7A0` charge `r11..r14` sans les sauvegarder : c'est le point d'entrée d'un thread,
  passé en `r5` à `8C23C698`, qui ne revient jamais.

Les trois `split` du cœur (`8C1F3488`, `8C1F5D54`, `8C2397FC`) suivent un `rts` et
commencent par des `mov.l r14,@-r15`.

### 3.3 Faux débuts : la rotation de boucle

Le motif est toujours le même. Metrowerks compile `while (cond) corps;` en entrée `bra cond`,
puis `corps`, puis `cond: … bt corps`. Ghidra lit ce `bra` d'entrée comme un appel terminal :
la fonction devient un thunk de 4 octets vers une « fonction » qui commence au test. Exemple
`all_parents_unqueued_for_destruction` :

```
8c03347c: bra 0x8c033490        <- vraie entrée (thunk_FUN_8c033490 pour Ghidra)
8c033480: mov.w @(4,r4),r0 ...  <- corps de boucle
8c033490: tst r4,r4             <- faux début FUN_8c033490
8c033492: bf 0x8c033480
```

Huit cas : `8C033490`, `8C03F1C8`, `8C0C310A`, `8C22FD56`, `8C22FD78`, `8C2397E2` (jeu),
`8C376840`, `8C385722` (SDK). Cinq autres thunks de ce genre ont été écartés parce que leur
cible a une autre référence ou suit une fin (`8C367DF8`, `8C36DBBE`, `8C37208E`, `8C3856F0`,
`8C3DEF14`).

**La suppression doit se faire sans auto-analyse.** Faite en post-script de l'import, elle est
annulée : l'analyseur headless relance l'auto-analyse après chaque script d'un `-import`, et la
détection des appels terminaux recrée les 8 fonctions (mesuré : « faux debuts supprimes 8 »,
puis les 8 de retour dans l'export). `CreateFunctionCmd.fixupFunctionBody` les recrée lui aussi,
car il relit le `bra` d'entrée comme un thunk. `ApplyBounds` (passe `post`) retire donc le
thunk (`setThunkedFunction(null)`) et supprime le faux début. Il recalcule ensuite le corps par
un simple suivi de flot (sauts suivis, appels non suivis, slots de délai inclus), et tout cela
dans la passe `-process … -noanalysis` de l'étape 4. Résultat, décompilé sur la copie de test :

```c
undefined4 TObject_all_parents_unqueued_for_destruction(int param_1)
{
  while( true ) {
    if (param_1 == 0) {
      return 1;
    }
    if ((*(ushort *)(param_1 + 4) & 1) != 0) break;
    param_1 = *(int *)(param_1 + 0x10);
  }
  return 0;
}
```

### 3.4 Mesure et convergence

Copies `build/p4-4-import-*` : import complet avec les pré-scripts de `rebuild.sh`, puis
étape 4 (`ApplyVtables`, `DreamcastRE`, `ApplyHierarchy`, `ApplyMethodNames`,
`ApplyFunctionNames`, `ExportFunctions`, sans `ApplyTypes`/`ApplyGlobals` qui ne changent pas
les fonctions). La référence sans bornes donne exactement 16 956 fonctions, comme
`symbols/functions.csv` : la reproduction est fidèle.

| Essai | Lignes du CSV | Fonctions après l'import | Fonctions après l'étape 4 | Perdues hors CSV |
|---|---|---|---|---|
| référence, sans bornes | — | 12 250 | **16 956** | — |
| 1 : règles `sinit`, `vtable`, `hierarchy`, `pool`, `prologue` (jeu), `thunk` | 994 | 13 308 | 17 955 | 11 (dont 8 faux débuts recréés : passe `post` dans l'import) |
| 2 : + pertes de l'essai 1 ; passe `post` dans l'étape 4 | 1 001 | 13 314 | 17 953 | 5 |
| 3 : + `prologue` dans le SDK, `appel`, `manuel` | 1 639 | 13 988 | 18 625 | 8 |
| 4 : `appel` étendu aux cibles du SDK | 1 682 | — | 18 668 | 4 ; 5 lignes « desassemblage impossible » |
| **final** : `appel` limité au jeu, 2 entrées `manuel` de plus | **1 666** | 13 994 | **18 631** | **2** |

Essai final contre la référence (`--compare`) :

```
A build/p4-4-import-base/functions-step4.csv: 16956 fonctions, 2257073 octets
B build/p4-4-import-bounds5/functions-step4.csv: 18631 fonctions, 2523090 octets
gagnees 1685: analyse/autre 1, analyse/game_text 2, analyse/sdk_text 45, create/game_text 994, create/sdk_text 577, create/sinit 40, split/game_text 5, split/sdk_text 21
perdues 10: analyse/autre 1, analyse/sdk_text 1, delete/game_text 6, delete/sdk_text 2
  perdue hors CSV: 8C001006 FUN_8c001006
  perdue hors CSV: 8C3610D2 mwRnaSetFx
lignes create/split absentes de B: 0 ; faux debuts encore dans B: 0
sdk_text: A {'ANALYSIS': 123, 'DEFAULT': 2229, 'USER_DEFINED': 1149} ; B {'ANALYSIS': 121, 'DEFAULT': 2612, 'USER_DEFINED': 1408}
```

- **+1 675 fonctions** (16 956 → 18 631) et +265 017 octets couverts par un corps de fonction.
  Les 1 666 lignes sont toutes appliquées, et les 8 faux débuts ont disparu.
- **+259 fonctions SDK nommées** par les signatures `DreamcastRE` (1 149 → 1 408
  `USER_DEFINED` dans `sdk_text`), parce que leurs débuts existent désormais.
- Les deux pertes hors CSV sont voulues. `8C001006` est une « fonction » d'un octet dans la zone
  système. `8C3610D2` (`mwRnaSetFx`, nom posé par `name_functions.py` depuis le message
  `E1207:mwRnaSetFx…`) est un faux début : la signature SDK place `_mwRnaSetFx` en `8C3610BC`,
  dont le corps de 108 octets couvre `8C3610D2`. `ApplyFunctionNames` le signale
  (« 1 adresse dans le corps d'une autre fonction »).
- Journaux de l'étape 4 : `ApplyMethodNames` passe de « 9 creation de fonction impossible »
  à 0, `ApplyHierarchy` de « 19 pas de fonction » à 0.
- **Point fixe** : `function_bounds.py --functions` sur l'export final n'ajoute aucune ligne
  (« dont 0 nouvelles lignes, 1666 conservees »).

**Effet de l'ordre de l'analyse.** Chaque itération a perdu quelques fonctions que la
référence avait, sans rapport direct avec le CSV : `8C0A5048`, `8C0FD128`, `8C114D64`,
`8C1B90E8`, puis `8C1B9278`. Toutes suivent un flottant chargé par `mova` + `fmov`. L'analyse
type ce flottant en `undefined8` (8 octets), qui déborde sur le début de la fonction suivante et
empêche son désassemblage. Dans la référence, la fonction était désassemblée avant que la
donnée soit typée. Avec les débuts imposés, l'ordre change. Le CSV cumulatif absorbe ces cas :
ils deviennent des lignes `pool` ou `vtable`, créées avant l'analyse, quand aucune donnée
n'existe encore. Pour la même raison, `ApplyBounds` efface une donnée `undefined*` ou pointeur
qui recouvre une adresse à créer.

Sans effet ni sur la hiérarchie ni sur les noms. `class_hierarchy.py --validate`, relancé sur
une copie du dépôt avec l'export borné comme `functions.csv`, donne un
`symbols/class-hierarchy.csv` **identique** : il ajoutait déjà ses propres débuts, dont 820
coïncident avec ceux du CSV. `name_functions.py` sur la même copie donne 16 lignes nouvelles
et 15 retirées sur 822 (par exemple `LoadBinModelCallBack` `8C03E3C4` et
`LoadBinMotionCallBack` `8C03E514` sont maintenant des fonctions). Il faudra les relire à
l'intégration.

### 3.5 Intégration dans `tools/rebuild.sh` (à faire par l'agent principal)

Ordre des scripts :

```
# étape 3 (import + auto-analyse)
-preScript SetupMemory.java  symbols/memory-map.csv
-preScript ApplyBounds.java  symbols/function-bounds.csv          # create/split, avant tout label
-preScript ImportLabels.java symbols/newserv-labels.txt
-preScript ImportLabels.java symbols/solo-enhancement-labels.txt
-preScript ImportLabels.java symbols/compiler-runtime-labels.txt
# étape 4 (-process … -noanalysis), en tête :
-postScript ApplyBounds.java symbols/function-bounds.csv post     # delete (+ revérification)
-postScript ApplyVtables.java …
```

`ApplyBounds` se place juste après `SetupMemory`, avant tout label (contrat). Un label
`function` mal placé dans le corps d'un début imposé devient une fonction imbriquée : c'est le
cas de `TPlyInventory_init30` (point 12), à corriger dans le fichier de labels. La passe `post` doit
être dans l'étape 4, pas dans l'import (§3.3). On peut appeler `tools/function_bounds.py
--check` dans la validation Python. `tools/function_bounds.py` (sans `--check`), lancé après une
reconstruction, ajoute les débuts encore manquants. Ce n'est pas obligatoire à chaque fois.

## 4. Vtables sans constructeur et orphelines

### 4.1 Les 61 vtables « sans ctor trouvé »

Le compte vient de `class_hierarchy.py --validate` : vtables sans nom, sans ctor, sans note
« ctor inline ». Il inclut les 7 orphelines. Pour chacune, on a classé les installateurs
(`symbols/vtables.csv`, colonne `installers`) selon la fonction qui les contient. On a aussi
cherché la valeur de la vtable dans toute l'image (littéraux de code, données), puis dans le
tas (`≥ 8C42A000`) des 23 dumps :

| Groupe | Nombre | Constat | Explication |
|---|---|---|---|
| Classes jamais construites | 40 | seul installateur : leur propre dtor ; aucune autre occurrence de la vtable dans l'image ; aucune classe dérivée ; vtable absente du tas des 23 dumps | code mort : vtable et dtor gardés par l'éditeur de liens, aucun `new` |
| Ctor dans un initialiseur statique | 1 | `8C26C4C4` est installée en `8C28D3B0`, dans l'initialiseur `8C28D3A4` (objet global `8C428AB0`, dtor `8C011FC4` enregistré par `__register_global_object`) | objet statique ; `class_hierarchy.py` ne balaie pas `8C28D390–8C28FB30` |
| Dtor non créé | 1 | `8C27DC20` : son dtor `8C18FFE0` était dans le corps de `FUN_8c18fee8` | réglé par les bornes (cible de vtable) |
| Bases à ctor toujours inliné | 12 | installateurs = dtor propre + ctors/dtors des classes dérivées ; `bad_exception`/`bad_alloc` dans `__unexpected` et `__nwa__FUl` | le ctor de la base n'existe pas hors ligne |
| Orphelines | 7 | voir §4.2 | — |

Aucun constructeur autonome ne manque donc à la hiérarchie : `wontfix`. On a relancé
`class_hierarchy.py` avec l'export borné : le résultat est le même (61). Deux améliorations
sont possibles dans `class_hierarchy.py`, qui n'appartient pas à ce chantier :
1. ajouter `8C28D390–8C28FB30` aux plages balayées (`GAME_TEXT`/`in_code`/`literal_pool`). La
   vtable `8C26C4C4` recevrait alors un ctor (l'initialiseur `8C28D3A4`) ;
2. noter « ctor inline dans les classes dérivées » pour les 12 bases (installateur dans un ctor
   d'une classe fille) et « jamais construite » pour les 40. Le compte « sans ctor trouvé »
   tomberait alors à 7, les orphelines.

### 4.2 Les 7 orphelines

`8C2EC9B8` (installée en `8C204334`, îlot SHC `8C1F3000–8C240000`), `8C386530`, `8C4033F4`,
`8C4037CC` (`_SFTIM_Tc2Time`, libsofdec), `8C40BFA4`, `8C40CCB0`, `8C58DB20` (installées dans
du code SDK). Elles ont toutes le motif « deux mots, puis des pointeurs de code » que cherche
`find_vtables.py`, mais leurs installateurs sont du code C compilé par SHC, qui n'a pas de
vtables C++. Ce sont des tables de pointeurs de fonctions C (callbacks de bibliothèques), donc
des faux positifs : `wontfix`. Conséquence : leurs « méthodes » portent des noms structurels
`vtXXXXXXXX_vNN` trompeurs. Un correctif possible dans `find_vtables.py` (hors chantier) :
n'accepter que des installateurs du cœur Metrowerks.

## 5. `FUN_8c03f2c4`

```
8c03f2c4:  rts
8c03f2c6:  nop
```

C'est une fonction vide. 71 littéraux de code la chargent, dans 35 fonctions (`sh4feat.py`,
`literal_refs`). Les chaînes vues dans 31 de ces appelants sont des messages d'erreur au format
`printf` : `"LoadBinModel: %s load failed."`, `"TBinModel: %s not found."`,
`"TmpBufRelease(%s) keycode no-match(%s)"`, `"NOT FOUND BLOCKINFO : ID=%d"`,
`"can't create ADXT-BGM #%d"`… C'est le `printf` de debug du jeu, compilé vide dans la version
commerciale : les appels et leurs arguments restent, le corps a disparu.

Nom proposé : `debug_printf` (provenance `heuristic:open-points`, confiance `probable`), à
ajouter par l'agent principal dans `symbols/function-names.csv` ou dans une règle de
`name_functions.py`. Ce chantier ne possède pas ces fichiers. Le nom exact d'origine est
inconnu : aucune chaîne ne le donne.

## 6. Impasses

- **Supprimer les faux débuts en post-script de l'import.** L'auto-analyse relancée par le mode
  headless les recrée (§3.3). Même chose avec `fixupFunctionBody`.
- **`pkill -f` dans le même shell.** Tuer l'analyse de test par motif de ligne de commande a tué
  le shell qui lançait la commande, car le motif apparaissait aussi dans sa propre ligne. On
  sélectionne désormais le processus par PID.
- **Méthode `disassemble(Address)`.** Le nom masque celui de `FlatProgramAPI`, et Ghidra refuse
  le script (« cannot override »). Une compilation `javac` contre les jars de Ghidra avant
  l'import évite de perdre 15 minutes.
- **Règle `pool` sans contrôle d'alignement ni de continuité.** Elle produisait 500 candidats,
  dont 30 ≡ 2 mod 4 et des étiquettes internes (cibles de `jmp` dans la même fonction). Les
  filtres « suit une fin » et « `jmp` externe » les écartent.
- **CSV indépendant de Ghidra** (toutes les règles appliquées sans regarder l'export). On
  obtient 13 613 lignes, presque toutes déjà des débuts. C'est inutilement lourd, d'où le choix
  du CSV cumulatif.
- **Règle `appel` vers les cibles du SDK** (essai 4). Des tables de données du SDK
  (`8C408338`, `8C40A13E`…) se décodent comme des `bsr`. Leurs « cibles » ne se désassemblent
  pas (`ApplyBounds` : « desassemblage impossible 5 »), et la plupart des sources n'étaient dans
  aucun corps de fonction. La règle a été limitée aux cibles de `game_text`, et les 37 lignes
  correspondantes retirées.
- **Étendre la règle `pool` au SDK, ou accepter un prologue après un `bra`.** Respectivement
  141 et 162 candidats supplémentaires. Ils contiennent des tables de `case` (adresses
  rapprochées `8C357DAA`, `8C357DAE`…) et des cibles de `jmp` internes. Règles abandonnées.
  Les 5 vraies entrées SDK perdues au fil des essais sont passées en `manuel`.
- **`8C1F55D4`** : aucune référence trouvée (littéraux, `bsr`, données). Non recréée.

## 7. Reproduire

```bash
python3 tools/check_types.py                     # contrôles [1] [2] [3], 0 erreur
python3 tools/function_bounds.py --check         # chaque ligne revérifiée sur l'image
python3 tools/function_bounds.py [--functions EXPORT.csv]   # ajoute les débuts manquants
python3 tools/function_bounds.py --explain-lost build/functions-00-autoanalysis.csv EXPORT_ETAPE3.csv
python3 tools/function_bounds.py --compare EXPORT_SANS.csv EXPORT_AVEC.csv
# import de test (≈ 20 min) sur une copie dédiée, puis étape 4 :
H=/opt/ghidra/support/analyzeHeadless; D=build/p4-4-import-test
$H $D psov2 -import build/baserom.bin -processor "SuperH4:LE:32:default" -loader BinaryLoader \
  -loader-baseAddr 0x8C000000 -scriptPath "$PWD/tools/ghidra" \
  -preScript SetupMemory.java $PWD/symbols/memory-map.csv \
  -preScript ApplyBounds.java $PWD/symbols/function-bounds.csv \
  -preScript ImportLabels.java $PWD/symbols/newserv-labels.txt \
  -preScript ImportLabels.java $PWD/symbols/solo-enhancement-labels.txt \
  -preScript ImportLabels.java $PWD/symbols/compiler-runtime-labels.txt
$H $D psov2 -process baserom.bin -noanalysis -scriptPath "$PWD/tools/ghidra;$(realpath ../misc/dc-re-ghidra)" \
  -postScript ApplyBounds.java $PWD/symbols/function-bounds.csv post \
  -postScript ApplyVtables.java $PWD/symbols/vtables.csv -postScript DreamcastRE.java \
  -postScript ApplyHierarchy.java $PWD/symbols/class-hierarchy.csv \
  -postScript ApplyMethodNames.java $PWD/symbols/method-names.csv \
  -postScript ApplyFunctionNames.java $PWD/symbols/function-names.csv \
  -postScript ExportFunctions.java $PWD/$D/functions.csv
```

## 8. Phase 7 : dette de la phase 6 (chantier 5)

_Tâches T010 et T011 de `specs/006-units-signatures-debt/tasks.md` (US4, SC-004, SC-005). Table
des points : `specs/006-units-signatures-debt/research.md` R4._

Chaque correction passe par un générateur : aucune sortie n'a été éditée à la main. Toutes les
mesures viennent des générateurs (`class_hierarchy.py --validate`, `pso_gc_match.py`,
`name_functions.py`, `function_bounds.py --check`, `check_globals.py`, `gen_sources.py --check`)
ou d'un passage `ApplyBounds`/`ApplyHierarchy`/`ApplyMethodNames`/`ApplyFunctionNames`/
`ExportFunctions` sur la copie `build/ghidra-p7-5`. Chaque générateur a été lancé deux fois :
sorties identiques (déterminisme).

### 8.1 Tableau

| # | Point | Statut | Preuve | Mesure |
|---|---|---|---|---|
| 1 | 4 classes identifiées par leur `m_name` (US2 phase 6) | fixed | règle « nom par init » de `class_hierarchy.py` (§8.2) ; les 4 noms sortent du générateur : `TWindowBase` vt8C272C30 (init `8C0DC770`), `TWindowAddition` vt8C275420 (`8C119658`), `TWindowMenuIconLine` vt8C281D98 (`8C1CD63C`), `TWindowMenuInfomation` vt8C282858 (`8C1DC634`) | 15 classes nommées en plus (858 → 873, 74,6 % → 75,9 %) ; dumps : 0 objet non conforme |
| 2 | Noms de classe en double | fixed | les constructeurs réutilisent la variable de nom d'une classe voisine ; la variable de la vraie classe n'est jamais lue (§8.3) | 3 noms partagés sur 7 vtables → 0 ; 4 vtables renommées |
| 3 | Plage de la libc Hitachi | fixed | `range:8C12B388-8C1307FE` : de `sqrtf` (le mot précédent, `8C12B384`, est le pool de `TObjNpcSoldierBase_create`) à la fin de `cosf` (`8C1307C4` + 58 ; `TOKeyGenericSw_ctor` commence en `8C130814`) | `third_party/hitachi_libc.c` : 106 → 116 fonctions (4 avant, 6 après) ; elles sortent des cibles de la propagation |
| 4 | Règle `ctor-init` (r4 = membre) | fixed | durcie : r4 doit être `this` à chaque site d'appel (§8.4) | 128 → 114 noms `ctor-init` ; les 14 retirés sont des initialiseurs de membres |
| 5 | `current_area` est l'étage | fixed | renommée `current_floor` dans `globals.csv` (ancien nom dans la note) et dans `check_globals.py` (`RANGES`, relation avec le champ +0x37C du joueur local) ; aucune autre référence comme identifiant (en-têtes, outils, `tests/mwshc/`) | `check_globals.py` : 0 erreur |
| 6 | 54 cibles de `game_mode_table` hors `functions.csv` | fixed | règle `table` de `function_bounds.py` (§8.5) | +54 lignes `create` `certain` (+4 lignes des règles existantes, §8.5) ; export de la copie : 19 276 → 19 334 fonctions, 0 perdue ; `check_globals.py` sans l'exception `FN_TABLES_UNSPLIT` sur cet export : 0 erreur |
| 7 | Préfixe de `8C05B4C8` (`TObjEneBm3FlyNest_v95`) | fixed | cause : `find_vtables.py` arrête une vtable à son premier mot nul ; la vtable de `TObjEneDD` a un slot NULL (virtuelle pure) en 93 et continue jusqu'au slot 108 (§8.6) | 19 noms corrigés (`TObjEneDD_v94`…`_v108`, `TObjEneDD_ST_v109`, `TObjWarpBase_v17`/`_v18`, `TItemTimerEvent_v06`) |
| 8 | `gen_types` régénéré à la main après de nouvelles preuves | fixed | `rebuild.sh` lance `gen_types.py` (écriture), puis `gen_types.py --check` | plus d'étape manuelle |
| 9 | Pivots anonymes (`8C1AD128`…) | — | transmis aux lecteurs (chantiers 2 et 3) | — |

### 8.2 Point 1 : nom écrit par une fonction d'initialisation

Le constructeur de `TWindowBase` (`8C0DB534`, et `8C0DB570`) appelle `TObject::TObject`,
installe sa vtable, puis appelle `8C0DC770` avec `r4 = this`. C'est cette fonction qui écrit
`m_name` (`mov.l @(8C312E10),r0 ; mov.l r0,@r13`). La règle de T007 ne lisait que les
écritures du constructeur lui-même.

Règle ajoutée : quand une vtable n'a aucun nom par la règle directe, un nom écrit sur son
propre `this` par une fonction appelée avec `r4 = objet` après l'installation de la vtable, et
qui n'installe elle-même aucune vtable (ce n'est pas un constructeur de base), est retenu. La
note dit « nom par init `<init>@<appel>><variable>` ». Ce nom ne remplace jamais une écriture
directe. Il vaut aussi pour les constructeurs inlinés dans une fabrique.

La règle nomme 15 classes : les 4 de la phase 6, plus `TObjBoss1Rock`, `TObjEneBalClawClaw`,
`TBoss3VoloptCore`, `TBoss3VoloptP02`, `TWindowShop`, `TWindowCheckBox`, `TItemWpnPartisan`,
`TItemWpnOnPartisan`, `TItemWpnOnSword`, `TItemWpnUnknownPartisan` et `TItemWpnUnknownSword`.
Aucun objet des dumps ne porte une de ces 15 vtables : les noms restent `probable`. Le contrôle
des dumps reste à 0 objet non conforme (9 905 objets).

### 8.3 Point 2 : variables de nom partagées

Pourquoi des doublons : le constructeur de la classe fille réécrit `m_name` avec la variable de
nom d'une classe voisine. Le même nom est donc écrit par deux constructeurs. Dans les trois
cas, la variable de la vraie classe existe, pointe sur la bonne chaîne et n'est lue par aucun
code (recherche de son adresse dans toute l'image) :

| Groupe | Variables de nom (ordre des sources) | Vtables (ordre du code) | Résultat |
|---|---|---|---|
| `TObjContainer*` | Base `8C30AFE0`, Item `AFE4`, Enemy `B080`, NoItem `B11C`, **AbeItem `B1B8` (jamais lue)**, AbeEnemy `B254` | 8C270240 (ctor `8C084208`) … 8C26FC90 (fabrique `8C085994`, entre NoItem et AbeEnemy) | 8C270240 garde `TObjContainerBase` ; **8C26FC90 = `TObjContainerAbeItem`** |
| `TObjEneDf2Bringer_Eff_*` | LanceTrace `8C316F60`, Rush `F64`, TpAbsorb1 `F68`, **TpAbsorb2 `F6C`**, **Laser `F70`** (F60, F6C, F70 jamais lues) | Rush `8C104134`, 8C274C34 `8C104438`, 8C274C18 `8C104704`, 8C274BC8 `8C104880` | 8C274C34 garde `TpAbsorb1` ; **8C274C18 = `TpAbsorb2`**, **8C274BC8 = `Laser`** |
| `TObjHexLine` | TOKeyCol `8C34CE70`, **TPlayerSonar `CE80`**, **TObjDFEndMove `CE98`** (jamais lues), HexLine `CEF4`, TOAttackableCol `CF8C` | 8C28CD74 sans nom (`8C261E64`), 8C28CDAC (`8C2620D8`), 8C28CD90 (`8C262700`) | **8C28CDAC = `TObjDFEndMove`** (speculative) ; 8C28CD90 garde `TObjHexLine` |

Règle (`resolve_shared_names`) : entre la variable de la classe nommée qui précède le groupe dans
le code et celle de la classe qui le suit, on prend les variables orphelines plus la variable
partagée. Si leur nombre égale celui du groupe, on les attribue dans l'ordre du code. Les
classes renommées sont `probable`, et la note garde « m_name ecrit `<nom partagé>` ». Dans le
cas `TObjHexLine`, il a fallu compter la classe sans nom 8C28CD74, codée dans la fenêtre, pour
obtenir la bijection : `TObjDFEndMove` reste donc `speculative`. `ApplyHierarchy` n'en tire aucun
nom de fonction, et `name_functions.py` ignore désormais les noms de classe `speculative`. On en
déduirait que 8C28CD74 est `TPlayerSonar`, mais la règle ne nomme pas une classe sans nom.

Vérification sur les dumps : les 83 objets de vtable 8C26FC90 portent bien `TObjContainerBase`
en `m_name`. Le contrôle compare désormais le nom écrit à l'exécution (`m_name ecrit`), et non le
nom de classe : 0 objet non conforme. Le nom `AbeItem` n'est donc pas `certain`. Indice
indépendant, newserv (`Map.cc`) : le type d'objet `0x0092`, « large box », est nommé
`TObjContainerBase` (le `m_name`), et `0x0093` est `TObjContainerAbeEnemy`. La fabrique de
`0x0092` est `8C085994`.

Effets sur les générateurs en aval :
- `pso_gc_match.py` : le libellé des dumps (`vtables.csv`) est le `m_name`. Quand
  `class-hierarchy.csv` montre que la classe écrit le nom d'une autre, son propre nom l'emporte
  (`TObjContainerAbeItem_dtor`).
- `name_functions.py` : une fabrique dont newserv donne le nom partagé reçoit le nom de la
  classe (`TObjContainerAbeItem_create`, `probable`).

### 8.4 Point 4 : `ctor-init` exige `r4 = this`

Mesure (même entrée, `--out` séparé) : la règle stricte retire 14 noms et en renomme 2.
`TBoss1Dragon_init_8C067144` et `TObjBoss2Tunnel_init_8C14BE78` perdent leur suffixe d'adresse,
devenu inutile. Les 14 retirés : `8C03B7E0`, `8C042C3C`, `8C042C78`, `8C042E38`, `8C042E74`,
`8C043398`, `8C04BF50`, `8C1380FC`, `8C184E90`, `8C19382C`, `8C244924`, `8C244A00`, `8C244AF4`,
`8C252B1C`. Ils reçoivent tous un membre (`this + k`) à un site d'appel. `8C04BF50`
(« `TWindowKeyBoardBase_init` ») le montre bien : il est appelé en `8C1E14AA` avec
`add #116,r4`, écrit 0 en `+0`, appelle `8C04BFA4` et rend `r4`. C'est le constructeur d'un petit
type embarqué, pas une méthode de la classe. Le cas avait déjà été décrit en
[23](23-name-propagation.md) § 3 et [25](25-analysis-names.md) § 3. Aucun vrai nom de
méthode n'est perdu.

Les candidats sont tracés par la règle désactivée `ctor-init-member` (constante
`CTOR_INIT_STRICT`). Les 8 initialiseurs déjà renommés par la phase 6 (`vec3_clear`…) gardent
leur nom de `analysis-names.csv`.

### 8.5 Point 6 : cibles de `game_mode_table`

`function_bounds.py`, règle `table` : pour chaque global de `globals.csv` listé dans
`FN_TABLES` (`game_mode_table` : `{init; run; release}` × 29), chaque mot non nul qui pointe dans
`game_text` devient une ligne `create`, `certain`, avec la note « cible de table de fonctions
`game_mode_table 8C2EECB0[i].champ` ». `--check` vérifie que l'adresse est toujours dans la
table et suit une fin de fonction. Les 54 cibles sont dans des trous (aucune n'est dans un corps
existant) et suivent toutes une fin de fonction. `ApplyBounds(post)` sur la copie : 58 créées,
0 perdue.

Les 4 autres lignes ajoutées par le même passage viennent des règles existantes (`8C159D00`
pool, `8C1875A8`, `8C2238B8`, `8C223A20` prologue). Le CSV n'avait pas été régénéré depuis le
dernier export, car `rebuild.sh` ne lance que `--check`.

L'exception `FN_TABLES_UNSPLIT` de `check_globals.py` reste dans le code jusqu'à l'intégration.
`rebuild.sh` lance `check_globals.py` avant Ghidra, sur le `functions.csv` du passage précédent,
et ce fichier ne contient pas encore les 54 fonctions. Vérifié sur l'export de la copie : sans
l'exception, 0 erreur.

### 8.6 Point 7 : slots au-delà d'un slot NULL

La vtable de `TObjEneDD` (8C26DCDC) se lit, à partir du slot 92 : `8C05A1E4, 00000000, 8C05B4C4,
8C05B4C8, …, 8C05ADC0, 00000000, 00000000` (en-tête de la vtable suivante). `find_vtables.py`
s'arrête au premier mot qui n'est pas un pointeur de code : 93 slots au lieu de 109. Les
méthodes 94 à 108 de `TObjEneDD`, héritées par 20 sous-classes, étaient attribuées par
`ApplyHierarchy` à la sous-classe la plus courte (`TObjEneBm3FlyNest`, 111 slots). Même motif
pour `TObjEneDD_ST` (slot 109), `TObjWarpBase` (8C2706E0, NULL en 16) et `TItemTimerEvent`
(8C283FCC, NULL en 5). Les 18 fonctions à plusieurs « définisseurs » de la phase 6 s'expliquent
toutes ainsi (mesure `build/p7-us5/shared_slots.py`).

Correction dans `pso_gc_match.py`, couche 5 : les vtables de `game_vtables` sont relues au-delà
d'un mot nul isolé. Deux mots nuls marquent l'en-tête de la vtable suivante. Une fonction tenue à
un tel slot par la vtable la plus haute reçoit `<Classe>_vNN`, provenance `vtable`, `probable`.
`ApplyMethodNames` passe après `ApplyHierarchy` et remplace le nom. Cela fait 19 noms (dont
`8C05B4C4`, `TBoss2Mine_v94` → `TObjEneDD_v94`). `8C05B4C8` devient `TObjEneDD_v95` : appelée
directement par `TObjEneMe1Canadin`, c'est une méthode de la famille `TObjEneDD`.

`vtables.csv` n'est pas modifié : 11 outils et scripts Ghidra lisent `n_methods` et ne gèrent pas
un slot nul (création de fonction en 0). Hors `game_vtables`, le même motif apparaît sur 3
tables du SDK (8C4037CC, 8C40BFA4, 8C58DB20, orphelines, voir §4.2). Ce sont des tables de
pointeurs C, non prolongées.

### 8.7 Impasses

- **Corriger `find_vtables.py`** (point 7) : c'est la cause, mais `n_methods` est lu par
  `class_hierarchy.py`, `class_layouts.py`, `gen_sources.py`, `coverage.py`, `memory_map.py`,
  `function_bounds.py`, `ApplyVtables.java` et `ApplyHierarchy.java`. Aucun ne prévoit un slot
  nul. La couche 5 de `pso_gc_match.py` corrige les noms sans toucher ce contrat.
- **Nommer une méthode à slot partagé d'après le plus petit ancêtre commun** (première idée
  pour le point 7) : le slot n'existe pas dans la vtable de cet ancêtre telle que la lit
  `vtables.csv`. C'est en cherchant pourquoi qu'on a trouvé le slot NULL.
- **Prendre le parent comme détenteur du nom partagé** (point 2) : cela ne règle que
  `TObjContainerBase`. Les deux autres groupes sont des frères.
- **Suffixer les doublons par l'adresse de la vtable** (ce que faisait `ApplyHierarchy`) : on
  garde un nom faux pour une classe sur deux.
- **Supprimer `FN_TABLES_UNSPLIT` tout de suite** (point 6) : le premier `rebuild.sh` échouerait
  à `check_globals.py`, qui tourne avant Ghidra sur l'export précédent.
- **Copie Ghidra non vierge** : la vérification se fait sur `build/ghidra-p7-5`, déjà nommée. Des
  noms `ANALYSIS` produits par les passages précédents restent (`8C2620D8`
  `TObjHexLine_8C28CDAC_ctor`, `8C04BF50` `TWindowKeyBoardBase_init`). Aucun script ne les
  efface, mais un `rebuild.sh` complet repart d'un projet neuf.
