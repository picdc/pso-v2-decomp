# 62 — Rendu FPSCR et `(this, ...)` dans Ghidra (phase 14, US1)

_2026-10-18. Chantier SC-001 : supprimer les doubles branches `cVarN = '\0'` du C exporté, sans
régression ; expliquer et corriger l'affichage `(this, ...)`._

## Résumé

- **Condition de sûreté vérifiée sur l'image** (`tools/ghidra/fpscr_safety.py`) : 138 fonctions
  écrivent le mode du FPU (`fschg`, `frchg`, `lds …,fpscr`). 129 le rendent sur tous les chemins.
  9 ne le rendent pas (bibliothèque `double` de SHC, `longjmp`, interruptions, fibres, code de
  démarrage) ; 11 autres les appellent et ne le rendent pas non plus. Ces 20 fonctions gardent le
  modèle d'appel par défaut. Fichier : `symbols/fpscr-safety.csv`.
- **Modèle `__mw_fpscr`** (`tools/ghidra/ApplyFpscrConvention.java`) : le `__stdcall` du `.cspec`
  de Ghidra, plus `FPSCR_SZ`, `FPSCR_PR`, `FPSCR_FR` en `<unaffected>`. Ajouté au programme par
  `SpecExtension`, posé sur 19 639 fonctions. 0 signature modifiée ; les 14 variadiques de
  [60](60-varargs.md) sont intactes.
- **Mesure** (`tools/ghidra/fpscr_render.py`) : fonctions à doubles branches FPSCR **3 094 →
  608 (÷ 5,1)** ; tests `cVarN == '\0'` 33 484 → 3 866 (÷ 8,7). Fonctions dont un appel reçoit un
  registre flottant non initialisé (`in_frN`, `in_drN`, `in_xdN`) : 1 560 → 404.
- **Reste** : les 608 fonctions contiennent toutes un appel **indirect** (méthode virtuelle,
  pointeur de fonction). Ghidra n'y applique aucun modèle de l'appelée. L'essai qui le corrige
  dégrade les arguments flottants : écarté (§5).
- **`(this, ...)`** : artifice de l'étape 3 d'`ApplyTypes.java`. 1 901 méthodes dont le flot ne lit
  que r4 deviennent `(this)` ; 1 234 restent `(this, ...)` (paramètres possibles en r5…).
- `python3 tools/check_types.py` : 0 erreur (inchangé). `tools/rebuild.sh` complet non lancé
  (consigne) : intégration à faire par l'agent principal.

## 1. Le problème

Ghidra modélise `fmov` ainsi (`SuperH4.sinc`) :

```text
if (!(FPSCR_SZ == 0)) goto <doubleWidth>;
FRn = *:4 @Rm;          # 32 bits
goto <skip>;
<doubleWidth>
XDRn = *:8 @Rm;         # 64 bits
```

`SetupMemory.java` fixe `FPSCR_SZ = FPSCR_PR = 0` à l'entrée des fonctions. Mais le modèle
`__stdcall` ne dit rien des bits FPSCR : après un `jsr`, le décompilateur ne connaît plus leur
valeur. Il copie le bit dans un `char cVarN = '\0'` et garde les deux branches ([45](45-codegen-patterns.md)
P6.1). Le C exporté de la phase 13 en contient 3 094 fonctions.

## 2. Condition de sûreté (`tools/ghidra/fpscr_safety.py`)

Dire « l'appel conserve SZ, PR et FR » n'est vrai que si chaque fonction qui change le mode le
rend avant de revenir. Le script le vérifie sur l'image, adresse par adresse :

- entrées : `symbols/functions.csv` (adresses seulement) ; désassemblage `sh-elf-objdump` ;
- une fonction « écrit le mode » si une instruction `fschg`, `frchg`, `lds Rm,FPSCR` ou
  `lds.l @Rm+,FPSCR` est **atteignable** depuis son entrée (branches suivies, appels non) ;
- interprétation abstraite de chaque chemin : SZ et PR en valeur absolue (0 à l'entrée), FR
  relatif à l'entrée (`E`, `!E`). Les copies de FPSCR (`sts fpscr,Rn`, `sts.l fpscr,@-r15`) sont
  suivies dans les registres et dans les mots de pile, avec les masques `and`/`or`/`xor`/`not`
  (constantes de `mov #imm`, `shll16`, pool littéral) ;
- un appel est supposé conserver le mode (récurrence), sauf vers une fonction que le script
  trouve non conservatrice : son résumé de sortie est appliqué (point fixe) ;
- à chaque sortie (`rts`, `rte`, saut terminal `jmp @rN`), le mode doit valoir SZ=0, PR=0, FR=E.

Résultat (`symbols/fpscr-safety.csv`, colonnes `address,verdict,exit_mode,provenance,confidence,note`) :

| Verdict | Nombre | Sens |
|---|---:|---|
| `restores` | 129 | écrit le mode et le rend sur tous les chemins (`certain`) |
| `exception` | 9 | revient dans un autre mode, ou l'analyse perd le mode |
| `caller` | 11 | n'écrit pas le mode mais appelle une exception sans le rétablir |

Les 20 fonctions écartées :

| Adresse | Nom (export) | Verdict | Mode à la sortie | Raison |
|---|---|---|---|---|
| 8C12F050 | `_log10` | exception | PR=1 | bibliothèque C `double` : `or lit(0x80000)` puis `rts` ([45] P6.11) |
| 8C12F09A, 8C12F218 | `FUN_…` (même bibliothèque) | exception | PR=U | un chemin rend PR=1 |
| 8C12BAB8 | `longjmp` | exception | U | recharge FPSCR depuis le `jmp_buf` |
| 8C37F0C4 | `buFbrExecFiberServer` | exception | U | fibres (`setjmp`/`longjmp`) |
| 8C37923C, 8C3799D8, 8C38631C | `syIntBrkRteRte`, `syIntMasterISR_2`, `vt8C386530_v01` | exception | U / FR=0 | gestionnaires d'interruption (`rte`, pile réinitialisée) |
| 8C407C58 | `FUN_8c407c58` | exception | FR=1 | code de démarrage (`mov r0,r15`, `ldc sr`) |
| 8C362A24, 8C362BEA, 8C3797AC, 8C37980A, 8C37F082, 8C37F598, 8C380202, 8C3806D2, 8C38628C, 8C3862CC, 8C38630C | fibres, interruptions, `vmsfs` | caller | U / FR | sauts vers les exceptions ci-dessus |

Contrôles :

- **Appels faits dans un autre mode** (l'hypothèse « SZ = PR = 0 à l'entrée » ne tient pas chez
  l'appelée) : seulement dans les exceptions et leurs appelants (8C407CD2 → 8C407E2E avec SZ=1 ;
  fibres avec mode inconnu). Aucun dans une fonction `restores`.
- **Exceptions atteintes indirectement** : mots de l'image égaux à leur adresse : vecteurs
  d'interruption (8C00F5C8…, 8C00F534…) et littéraux de leurs appelants. Seul 8C37F598
  (`_buExecServer`) a une adresse dans les données (8C578468, fibre VMU). Risque résiduel faible,
  limité au serveur de fibres du SDK.
- **Analyse imprécise mais prudente** : un mode perdu (`U`) classe la fonction en exception
  (`probable`), jamais en `restores`.

## 3. Mise en œuvre

`tools/ghidra/ApplyFpscrConvention.java <symbols/fpscr-safety.csv>` (FR-008 : jamais à la main) :

1. lit le `<default_proto>` du fichier `.cspec` de la langue (via
   `SleighCompilerSpecDescription.getFile()`), le renomme `__mw_fpscr` et ajoute les trois
   registres à `<unaffected>`. Installation par `SpecExtension.addReplaceCompilerSpecExtension` ;
   un second passage voit le même document et ne change rien (vérifié) ;
2. pose `__mw_fpscr` sur toutes les fonctions sauf : verdict autre que `restores` ; corps qui écrit
   le mode sans verdict `restores` (garde-fou pour une fonction absente du CSV : 0 cas) ; thunks
   (312) et externes ;
3. compare, pour chaque fonction modifiée, la signature avant et après (types, noms, stockage,
   `...`, stockage personnalisé, source). Écart → retour au modèle précédent. Journal :
   `ApplyFpscrConvention: __mw_fpscr pose sur 19639 fonctions …; 0 signatures modifiees`.

Autres changements :

- `ExportDecomp.java`, `DecompileAt.java` : `setConventionPrint(false)`. Sinon chaque prototype
  devient `void __mw_fpscr f(...)` (19 947 occurrences au premier essai).
- `tools/rebuild.sh` : `fpscr_safety.py --out symbols/fpscr-safety.csv` et
  `this_only.py --out build/signatures/this-only.csv` après `infer_signatures.py` ;
  `ApplyFpscrConvention.java` après `ApplyDataTables.java` (après `ApplyTypes`, qui remet le
  modèle par défaut sur les fonctions qu'il signe) ; journal grepé.

## 4. Mesure

Méthode reproductible : copie `build/ghidra-p14-1` recopiée de `build/ghidra`, entrées
`symbols/` de `HEAD` (pour ne pas mêler les chantiers parallèles), puis `ApplyTypes`
(+ `this-only.csv`), `ApplyGlobals`, `ApplyDataTables`, `ApplyFpscrConvention`, et
`ExportDecomp` vers le scratchpad.

```bash
python3 tools/ghidra/fpscr_render.py build/decomp <export>          # avant / après
python3 tools/ghidra/fpscr_render.py <export> --list                 # fonctions restantes
```

Définition : une fonction a des doubles branches FPSCR si une variable `cVarN`/`bVarN` qui ne
reçoit que des constantes `'\0'`/`'\x01'` (copie du bit) est comparée à `'\0'`. La variante large
(`doubled(…, strict=False)`) compte aussi les vrais `char` (8C1CA46C) : 3 104 → 621.

| Mesure | Avant (`build/decomp`) | Après |
|---|---:|---:|
| fonctions à doubles branches FPSCR | 3 094 | **608** |
| tests `cVarN == '\0'` | 33 484 | 3 866 |
| fonctions avec `in_FPSCR_*` | 9 | 9 |
| fonctions dont un appel reçoit `in_frN`/`in_drN`/`in_xdN` | 1 560 | 404 (28 nouvelles, `CONCAT44(x,in_fr5)` d'appelées mal typées) |
| `njPrint` dont le format est une chaîne `s_…` | 212 / 314 | 273 / 314 |
| prototypes `(this, ...)` | 3 135 | 1 234 |
| fonctions dont le C change | — | 5 175 |
| durée de l'export (19 970 fonctions) | 136 s | 122 à 174 s |

La durée varie avec la charge de la machine (quatre chantiers en parallèle) : aucun écart
significatif. Les 14 prototypes variadiques sont identiques ; `check_types.py` : 0 erreur.

### Cinq exemples

| Adresse | Fonction | Lignes avant → après | Tests avant → après |
|---|---|---:|---:|
| 8C0BA3BC | `vt8C271724_v06` (prouvée, `TTecBarta_8C0B9A94.cpp`) | 65 → 34 | 2 → 0 |
| 8C102AAC | `TRaderMapCore_update` | 414 → 263 | 24 → 0 |
| 8C12352C | `TOKurage_run_task` | 1 663 → 605 | 204 → 0 |
| 8C3CC2B4 | `njCheckOverlappedRect` (Ninja) | 3 100 → 1 180 | 328 → 0 |
| 8C03C2E4 | `death_drop_init_from_node1` | 46 → 46 | 3 → 3 (reste : appel virtuel) |

8C0BA3BC après (avant : [60](60-varargs.md) §7) :

```c
void vt8C271724_v06(vt8C271724 *this)
{
  njPrint(0x1e0014,s_POWER____f_8c311300);
  njPrint(0x1e0015,s_USE_TP____d_8c31130c);
  njPrint(0x1e0016,s_CH_SPD____d_8c311318);
  njPrint(0x1e0017,s_SPEED____f_8c311324);
  njPrint(0x1e0018,s_SCOPE____f_8c311330);
  njPrint(0x1e0019,s_MENTAL____f_8c31133c);
  return;
}
```

L'argument flottant poussé reste absent (impasse de [60](60-varargs.md) §8, inchangée).

8C03C2E4, inchangé, car le seul appel est virtuel :

```c
  cVar4 = '\0';
  cVar3 = '\0';
  (**(code **)(*(int *)(param_2 + 0x18) + 0x138))(1,auStack_18);
  if (cVar4 == '\0') {
    dVar1 = (double)CONCAT44(*(undefined4 *)(param_2 + 0x40),in_fr3);
  …
```

## 5. Impasse : les appels indirects

Pour un appel indirect, le décompilateur n'a pas de fonction appelée : il prend son « modèle
d'évaluation des appelées » (`evalfp_called`, `coreaction.cc`, `ActionDefaultParams`), qui vaut le
modèle par défaut. Ghidra 12.1.2 n'a pas d'option pour le changer
(`ProgramCompilerSpec.getPrototypeEvaluationModel` : « TODO: Currently no option »), et une
extension ne peut pas remplacer `__stdcall` (`SpecExtension.checkPrototype`).

Essai (non retenu) : champ `evalCalledModel` de `BasicCompilerSpec` posé par réflexion à
`__mw_fpscr` avant `openProgram`, dans `ExportDecomp`.

| Mesure | Sans | Avec |
|---|---:|---:|
| fonctions à doubles branches | 608 | **2** (exceptions elles-mêmes) |
| fonctions avec argument `in_fr`/`in_dr`/`in_xd` | 404 | 707 (448 nouvelles, 145 corrigées) |
| `njSqrt(in_…)` | 0 | 25 |

Régression constatée : l'argument flottant est lu dans `fr5` (registre 0x210) au lieu de `fr4`
(0x214) et le calcul qui le prépare disparaît. 8C01DAF0 : `njSqrt(fVar10 * fVar10 + x * x)`
devient `njSqrt((f32)in_dr4)` ; 8C01B5CC : la constante -20000.0 de `TWindowBase_set_priority`
disparaît. Contre-essais (`DiagPcode`, non versionnés) : avec une copie identique de `__mw_fpscr`
sous un autre nom comme modèle d'évaluation, ni correction ni régression ; avec SZ et PR seuls, ni
l'une ni l'autre. Mécanisme non identifié. L'essai est retiré ; à reprendre seulement avec une
explication.

Autres pistes, non essayées : surcharge de signature à chaque site d'appel virtuel (fige les
paramètres) ; types de pointeurs de fonction à modèle `__mw_fpscr` pour les emplacements de
vtables (`classes.h`).

## 6. `(this, ...)`

**Cause.** Étape 3 d'`ApplyTypes.java` : une méthode sans ligne dans `signatures.csv` et sans
paramètre reçoit `this` typé. Un prototype verrouillé à un seul paramètre masquerait les
arguments suivants aux sites d'appel ; l'étape marque donc la fonction variadique, d'où
`(this, ...)` sur 3 135 fonctions. Ce ne sont pas des variadiques ([60](60-varargs.md) §3).

**Correction.** `tools/ghidra/this_only.py` lit le flot de données de `infer_signatures.py`
(`build/signatures/flow.pkl`) et liste les fonctions qui ne lisent aucun registre de paramètre sauf
r4, aucun flottant, aucun mot de pile, sans r5..r7 vivant à un appel indirect ni drapeau d'analyse
(11 588 fonctions). `ApplyTypes.java` (3ᵉ argument optionnel) les déclare `(this)`, non
variadiques. Un second passage sur une copie déjà typée retire `...` (idempotent).

| | Nombre |
|---|---:|
| `(this, ...)` → `(this)` | 1 901 |
| `(this, ...)` restants (paramètres possibles en r5…) | 1 234 |
| sites d'appel de ces 1 901 fonctions | 1 219 |
| sites qui perdent un 2ᵉ argument | 3 |

Les trois arguments perdus ne sont pas lus par l'appelée : `TFogEditor_read_horizontal`
(8C1184F4) et `TWindowDD_WS_Word_reload_list` (8C216454) écrivent r5 avant de le lire ;
`TWindowKeyBoardBase_key_enter` (8C1E2DBC) ne touche ni r5 ni fr4.

## 7. Fichiers

| Fichier | Rôle |
|---|---|
| `tools/ghidra/fpscr_safety.py` | condition de sûreté → `symbols/fpscr-safety.csv` |
| `tools/ghidra/ApplyFpscrConvention.java` | modèle `__mw_fpscr`, pose, contrôle des signatures |
| `tools/ghidra/fpscr_render.py` | mesure des doubles branches (un ou deux exports) |
| `tools/ghidra/this_only.py` | méthodes à r4 seul → `build/signatures/this-only.csv` |
| `tools/ghidra/ApplyTypes.java` | étape 3 : `(this)` pour la liste |
| `tools/ghidra/ExportDecomp.java`, `DecompileAt.java` | nom du modèle non imprimé |
| `tools/rebuild.sh` | trois étapes ajoutées |
| `symbols/fpscr-safety.csv` | nouveau, dérivé (150 lignes), versionné |

## 8. Points à vérifier par l'agent principal

- Lancer `tools/rebuild.sh` : `build/decomp` change dans environ 5 200 fonctions. Les générateurs
  qui lisent l'export précédent (`field_names.py`, `translation_units.py`, `gen_sources.py`)
  peuvent bouger au passage suivant : point fixe à confirmer (SC-005).
- `symbols/fpscr-safety.csv` dépend de `symbols/functions.csv` (passage précédent), comme les
  autres générateurs ; même résultat avec ou sans `../misc`.
- Les mesures ont été faites avec les entrées `symbols/` de `HEAD` ; les changements des autres
  chantiers (US2 : `globals.csv`) n'y sont pas.

## 9. Auto-contrôle

Graine 2026, 20 éléments relus contre le désassemblage :

- 12 lignes de `symbols/fpscr-safety.csv` : 11 `restores` (8C38A84C, 8C3A221C, 8C3B55A0,
  8C3B57DC, 8C397DA8, 8C411D58, 8C3AF04C, 8C412290, 8C41114C, 8C3B5248, 8C3B07E4 : paires
  `fschg` ou `frchg` sur tous les chemins ; le second `fschg` est dans le délai du `rts` pour
  8C41114C, 8C38A84C et 8C412290 ; ceux de 8C3AF04C sont après le premier `rts`, dans un bloc
  atteint par branche) et 1 `caller` (8C3862CC, saut terminal `jmp @r0` vers l'exception
  8C38631C) : **12/12 conformes**.
- 8 méthodes passées à `(this)` (8C08187C, 8C0F9E4C, 8C154D94, 8C157B94, 8C1B2898, 8C22EFB4,
  8C07B088, 8C24BE90) : aucune lecture de r5..r7 ni de fr4..fr11 avant écriture dans le corps :
  **8/8 conformes**.

Total : **20/20**.
