# 30 — Signatures par analyse du flux de registres (phase 7, US3)

_Rédigé le 2026-10-16. Tâches T007 à T009 de `specs/006-units-signatures-debt/tasks.md`._

Jusqu'à la phase 6, `symbols/signatures.csv` ne contenait que **592 prototypes** : handlers 6x et
commandes (newserv), opcodes de quête (table de dispatch) et 22 méthodes écrites à la main
([08-types](08-types.md)). Ghidra affichait donc `param_1`, `in_r5`, `(T *this, ...)` et, faute de
type de retour, **éliminait comme code mort** les calculs faits sur la valeur rendue par une fonction
qu'il croyait `void`.

Ce chantier ajoute **4 039 prototypes** (paramètres et retour typés), lus dans le code SH-4 par une
analyse de flux de registres, puis vérifiés contre trois sources indépendantes. `signatures.csv` passe
de 592 à **4 631** lignes (`typed` de `tools/coverage.py`).

| Fichier | Rôle |
|---|---|
| `symbols/analysis-signatures.csv` | 4 039 prototypes : `address,name,signature,provenance,confidence,note`, provenance `analysis`, confiance `probable`, note = indices |
| `tools/gen_types.py` | fusionne ce fichier dans `symbols/signatures.csv`, par adresse (§5) |
| `tools/ghidra/ApplyTypes.java` | changement minimal : une ligne de provenance `analysis` ne renomme jamais la fonction (§5) |
| `tools/signatures/`, `tools/infer_signatures.py` | décodeur SH-4, analyse de flux, synthèse, écriture du CSV (§2) |

## 1. Convention d'appel observée (mwshc 2.4, SH-4)

Ce que le code montre, et que l'analyse utilise :

- **Entiers et pointeurs** : r4, r5, r6, r7, puis la pile. Le 5ᵉ mot est en `@r15` **à l'entrée**
  (`@(0,r15)` avant tout empilement), le 6ᵉ en `@(4,r15)`, etc.
- **Flottants simple précision** : fr4 à fr11, **dans l'ordre de déclaration et indépendamment des
  entiers** (déjà établi par `tests/mwshc/floats.cpp`). Conséquence : l'ordre relatif d'un entier et
  d'un flottant n'est pas observable dans les registres. Convention retenue : `this`, puis les
  entiers, puis les flottants (équivalent pour l'ABI et pour Ghidra, qui affecte les registres par
  genre).
- **Retour** : r0 (entier, pointeur) ou fr0 (flottant).
- **Paramètres courts** : c'est l'appelant qui étend (`exts.w`, `extu.b`…) ; l'appelé ne réétend pas un
  paramètre `short` (contre-épreuve `tests/mwshc/xfail_short_promotion.cpp`). Un `exts.w` dans l'appelé
  désigne donc un paramètre `int`, sauf pour le drapeau caché des destructeurs (ci-dessous).
  > **Correction (phase 10)** : cette règle est fausse. L'appelé étend lui-même un paramètre `short`,
  > `unsigned short` ou `char` quand il l'utilise ; l'appelant n'étend que pour **élargir** une valeur
  > étroite vers un paramètre `int`. Preuve `tests/mwshc/units/TSwitch.cpp` (8C03D33C,
  > `switch_flag_clear(unsigned short id, short floor)` : `exts.w r5,r14`, `extu.w r4,r1`). Voir
  > [45 P2.4](45-codegen-patterns.md#p24-extension-des-short-et-des-char). La règle de
  > `tools/signatures/synth.py` est corrigée en conséquence ([43](43-proof-feedback.md) §2).
- **Destructeurs Metrowerks** : `X * X_dtor(X * this, s16 flags)` ; l'appelé fait `exts.w r5` puis
  `cmp/pl` (libération si `flags > 0`) et **renvoie `this`** (r0 = r4 à chaque retour ; 546 destructeurs
  recompilés à l'identique, `tests/mwshc/dtors.cpp`).
- **Constructeurs** : renvoient `this`, souvent rechargé depuis la pile (`mov.l @r15,r0`) ou relayé par
  le retour du constructeur parent.
- **r0 registre de travail** : `mov.b @(d,Rm),r0`, `mov #imm,r0` puis `mov.b r0,@(…)`, indexation
  `@(r0,Rn)`. Un r0 défini au `rts` ne prouve donc **pas** une valeur de retour (§3.4).
- **Appels** : r0–r7, fr0–fr11, MACH/MACL, PR détruits ; r8–r14 conservés.

## 2. Méthode

### 2.1 Décodeur et flux (`tools/signatures/sh4dec.py`, `flow.py`)

Un décodeur SH-4 complet (registres lus/écrits, entiers et flottants, accès mémoire, branchements à
créneau, FPSCR.SZ basculé par `fschg`) alimente une **analyse de flux par chemins** : pour chaque
fonction, depuis l'entrée, l'état associe à chaque registre l'ensemble de ses **origines possibles**
(paramètre r4..r7 + décalage, paramètre fr4..fr11, pointeur de pile + décalage, constante, valeur
étendue, valeur rendue par l'appel en tel site, registre détruit par un appel, valeur locale). Les
états sont réunis aux jonctions (union, avec absorption pour garantir la terminaison des boucles). La
pile locale est suivie (un `this` rangé en `@(d,r15)` puis rechargé garde son origine).

Ce qui en sort, par fonction :

- les **paramètres lus** : r4..r7 et fr4..fr11 lus avant écriture sur au moins un chemin ; un appel
  direct « lit » les paramètres de l'appelé, ce qui oblige à itérer : **point fixe en 6 passes** sur
  les 19 276 fonctions (19 276 → 379 → 46 → 11 → 1 → 0 changements) ;
- les **arguments de pile** (`@(d,r15)` d'offset ≥ 0 à l'entrée) ;
- pour chaque paramètre : déréférencements (offset, largeur, flottant), usages entiers (décalages,
  `and/or/xor`, multiplications, comparaisons signées `cmp/ge|gt|pz|pl` ou non signées `cmp/hs|hi`),
  conversion en flottant (`lds …,fpul`), passage tel quel à un appelé (registre) ;
- au `rts` : l'origine de r0/fr0 et le fait que r0 ait été **écrit par la fonction et non relu** ;
- à chaque site d'appel : l'origine des arguments posés par l'appelant, et l'usage que l'appelant
  fait du r0/fr0 rendu (lu, déréférencé, comparé, passé à un autre appel, rangé).

### 2.2 Synthèse du prototype (`tools/signatures/synth.py`)

Pour chacune des 11 411 fonctions nommées sans signature :

**Arité.** `n` paramètres entiers = indice du plus haut registre lu (un trou, r4 non lu mais r5 lu,
donne un paramètre inutilisé `int argN`). **Garde** : si un site d'appel laisse le registre suivant non
fixé (détruit par un appel précédent), il n'y a pas d'autre paramètre ; si au contraire tous les sites
le fixent, un paramètre non lu est possible et la fonction est **écartée**. Sans site d'appel direct
(méthodes virtuelles), l'arité doit être **la même pour toutes les implémentations du slot** (slot
rattaché à la plus haute classe de `class-hierarchy.csv` qui le possède, slots lus dans les vtables
de `vtables.csv`).

**Types des paramètres**, par ordre de priorité :

| Indice | Type |
|---|---|
| r4 d'une méthode (`<Classe>_vNN`, `_dtor`, `_ctor*`, `_run_task`, `_render`, `_render_shadows`, slot de `method-names.csv`, ou préfixe de classe avec `this` déréférencé), accès dans `sizeof(Classe)` | `Classe * this` (structure de `classes.h`/`objects.h`) |
| r5 d'un destructeur avec `exts.w r5` | `s16 flags` |
| passé tel quel à un paramètre typé d'un appelé (prototypes existants ou déjà synthétisés, 3 passes) | ce type |
| déréférencé | `void *` ; `f32 *` si seuls des flottants en +0/+4/+8 (vecteur) |
| non déréférencé, mais les appelants passent une adresse de pile, une adresse de l'image ou `paramètre+décalage` | `void *` ; `char *` si toutes les adresses passées sont des chaînes |
| usage entier ; comparaison signée / non signée | `int` ; `s32` / `u32` |
| tous les appelants étendent par `extu.b`/`extu.w`/`exts.w` (et passent au plus des constantes dans la plage) | `u8` / `u16` / `s16` ; **phase 10** : `int` (valeur étroite promue), sauf si l'appelé ne fait que la ranger à la même largeur ([43](43-proof-feedback.md) §2) |
| **phase 10** : une seule sorte d'extension appliquée par l'appelé au registre du paramètre (`exts.w`, `extu.w`, `exts.b`, `extu.b`) | `s16` / `u16` / `s8` / `u8` ([45 P2.4](45-codegen-patterns.md#p24-extension-des-short-et-des-char)) |
| ni déréférencé, ni usage entier, ni indice chez les appelants (« opaque ») | **fonction écartée** |

Aucun type n'est inventé : seuls les types de `base.h`, `objects.h`, `classes.h` et `commands.h`
sont utilisés (ceux que `check_types.py` connaît et que `ApplyTypes.java` charge **avant** d'appliquer
les signatures ; ceux de `globals.h`/`data.h` ne sont chargés qu'ensuite par `ApplyGlobals`). Un type
Ninja/Shinobi (`NJS_MATRIX *`, `NJS_CNK_OBJECT *`…) n'existe pas dans nos en-têtes : `void *`.

**Retour.**

1. Des appelants lisent r0 → valeur ; pointeur si un appelant le déréférence ou le passe à un
   paramètre pointeur (type de ce paramètre s'il est unique) ; `u32` si comparé non signé ; sinon
   `int`. Des appelants lisent fr0 → `f32`. La fonction doit alors définir r0 (resp. fr0) sur **tous**
   ses chemins de retour, sinon elle est écartée.
2. r0 = r4 inchangé à chaque retour → type du premier paramètre (destructeurs, `this` des
   constructeurs, fonctions qui rendent leur argument) ; constructeur qui relaie le retour d'un
   constructeur parent → `Classe *`.
3. Sinon, verdict côté appelé : r0 **non écrit** sur un chemin de retour → `void` ; r0 **écrit par la
   fonction et non relu** avant chaque retour → valeur (constante → `int`, `this+décalage` →
   `void *`) — un compilateur optimisant n'écrit pas une valeur morte ; r0 relu après écriture
   (registre de travail) → `void` seulement si au moins 2 appelants directs l'ignorent, sinon écartée.
4. Slot virtuel sans appelant direct : retour commun aux implémentations (une implémentation non
   triviale qui laisse r0 non écrit rend le slot `void` ; deux verdicts contradictoires écartent).

**Bibliothèque C du SDK** (`sh4nlfzn`, noms `sdk-exact/certain`) : 13 prototypes ISO C (`strcat`,
`strchr`, `strcmp`, `strcpy`, `strlen`, `strtol`, `tolower`, `toupper`, `vsprintf`, `longjmp`,
`memset`, `rand`, `fabsf`), retenus seulement si les registres lus concordent ; `strcpy` lit r6
d'après le flux, mais par l'assistant `_slow_strcpy` à convention non standard (balayage linéaire :
r4, r5). Les autres fonctions de `sh4nlfzn` (assistants `_divls`, `_quick_mvn`… à arguments en r0/r1)
et le runtime de `compiler-runtime-labels.txt` sont exclus. Les variadiques (`njPrint`,
`debug_printf`…) ne sont pas écrits.

Chaque ligne porte ses indices dans `note`, par exemple :

```
8C0381FC,PSOV2Encryption_encrypt,void PSOV2Encryption_encrypt(void * arg1 | void * arg2 | int arg3),analysis,probable,
  17 site(s) d appel; r7 non fixe a un site d appel; r4 void *: deref et passe a un parametre void *;
  r5 void *: les appelants passent parametre+0x280/ parametre+0x4/ parametre+0x8; r6 int: entier;
  retour void: r0/fr0 ignores par les 17 appelants directs
```

### 2.3 Régénérer

Les outils sont versionnés dans `tools/signatures/` (`sh4dec.py`, `flow.py`, `synth.py`, `emit.py`)
avec un point d'entrée unique :

```bash
python3 tools/infer_signatures.py           # écrit symbols/analysis-signatures.csv (≈ 105 s)
python3 tools/infer_signatures.py --check   # n'écrit rien dans symbols/, sortie 1 si le fichier diffère
python3 tools/gen_types.py && python3 tools/gen_types.py --check && python3 tools/check_types.py
```

Intermédiaires dans `build/signatures/` : `flow.pkl` (flux de toutes les fonctions) et
`candidates.csv` (chaque candidate, son prototype ou son motif de rejet, ses indices). Régénération
vérifiée depuis un `build/signatures/` vide, deux fois de suite (et avec deux `PYTHONHASHSEED`
différents) : fichier identique octet pour octet.

Entrées (lecture seule), et passage dont elles proviennent dans `tools/rebuild.sh` :

| Entrée | Rôle | Passage |
|---|---|---|
| `build/baserom.bin` | code analysé | courant (`make_baserom.py`) |
| `symbols/functions.csv` | bornes et noms des fonctions | **précédent** (export Ghidra) |
| `symbols/function-names.csv` | provenance `propagation:ctor-init` (pas de `this`) | courant si lancé après `name_functions.py` |
| `symbols/method-names.csv`, `class-hierarchy.csv`, `vtables.csv` | slots virtuels, classes des méthodes | courant si lancé après `pso_gc_match.py` / `class_hierarchy.py` |
| `symbols/types/classes.h` (+ `base.h`, `objects.h`, `commands.h`) | structures de `this`, `sizeof` | **précédent** (`class_layouts.py` tourne après `gen_types.py`) |
| `symbols/signatures.csv` (lignes non `analysis`) | prototypes connus, propagés | précédent (sortie de `gen_types.py`, ses lignes `analysis` sont ignorées) |
| `symbols/sdk-matches.csv`, `compiler-runtime-labels.txt` | libc ISO C, exclusion du runtime | stables |
| `tests/mwshc/*.cpp` | notes de concordance seulement | courant |

Place conseillée : après `name_functions.py` et avant `gen_types.py`. Comme `name_functions.py` et
`class_layouts.py`, l'étape dépend de `functions.csv` et `classes.h` du passage précédent : point fixe
au passage suivant. Les validations et mesures de travail (`val_proofs.py`, `val_mangled.py`, `demangle.py`,
`measure.py`) restent dans `build/p7-us4/` (non versionnées).

## 3. Vérifications

### 3.1 `check_types.py` : 0 erreur

```
[2] signatures: 4631 lignes, 0 erreurs
    method  4061 signatures: 3260 avec nb de parametres = registres lus, 801 avec plus de parametres que de registres lus
check_types: OK (0 erreurs)
```

Les 801 « plus de paramètres que de registres lus » sont attendus : le balayage linéaire de
`check_types` s'arrête au premier appel ou saut, alors que le flux suit tous les chemins et les
paramètres transmis aux appelés (par exemple `this` transmis au destructeur parent).

### 3.2 Contre les sources recompilées à l'identique (`tests/mwshc/*.cpp`)

633 fonctions ont une source mwshc qui recompile à l'octet ; 460 d'entre elles sont dans les
signatures retenues (152 écartées, 21 hors candidates). Résultat, en comparant le genre des paramètres
(entier / pointeur / flottant) et du retour (`void` / valeur / pointeur / flottant) :

| | concordent | divergent |
|---|---|---|
| arité (entiers et flottants) | **460** | 0 |
| type de retour | **460** | 0 |
| genre des paramètres | 459 | 1 (`TParticleCtrl_create_wrap` : `int` pour un `void *c` que la source passe tel quel ; les deux genres compilent à l'identique) |

Les 462 lignes concernées le disent dans leur note (« arite et retour concordent avec la source
recompilee a l identique tests/mwshc/… »). Elles restent `probable` : la promotion en `certain` passe
par `symbols/proofs.csv` (fichier `symbols/signatures.csv`), que ce chantier ne modifie pas ; c'est
une piste directe pour l'intégration (une ligne de preuve par fonction promeut la signature).

### 3.3 Contre les noms C++ décorés du SDK (modem, runtime C++)

Les bibliothèques C++ du SDK gardent des noms décorés (`_GetMCR__6SCC_PCFv`,
`__country_CheckAllSregDefaults__FPUc`) qui **encodent les paramètres**. Un démangleur minimal
(`build/p7-us4/demangle.py`) donne l'arité attendue (plus `this` pour une méthode) : sur les 164
signatures retenues comparables, **164 arités concordent** ; genres : 137/139 concordent (2 entiers
du nom pris pour des pointeurs).

C'est cette validation qui a fait **abandonner** une première règle (§4.1).

### 3.4 Contre les signatures existantes

Sur les 592 signatures newserv/manuelles, le flux ne lit jamais plus de registres que déclarés, sauf
3 handlers de quête dont le décodeur laisse une valeur en registre (déjà connu, [08](08-types.md)
§2.1) ; les « moins » sont des paramètres inutilisés (`cmd` non lu…).

### 3.5 Relecture

Trois échantillons aléatoires de 10 à 20 signatures ont été relus sur le C exporté et le
désassemblage pendant la mise au point ; chaque défaut trouvé a donné une règle (constructeurs qui
rechargent `this` de la pile, retour de valeur ignoré par les appelants, destructeurs, chaînes).

## 4. Impasses et limites

### 4.1 Arité déduite des appelants : abandonnée

Première idée : si tous les appelants fixent r5 avant l'appel, r5 est un paramètre (inutilisé). Les
noms décorés l'ont réfutée : 33 des 374 premières signatures comparables avaient une arité fausse, presque toutes par excès
(`_send_interrupt__Fv(int, int, int, int)` au lieu de `(void)`) — les appelants de mwshc calculent
couramment des temporaires dans r4–r7 avant un appel. La règle a été inversée en **garde** : un
registre suivant fixé à tous les sites rend l'arité douteuse et écarte la fonction.

### 4.2 Retour « void » parce que les appelants ignorent r0 : insuffisant seul

`TGStream_read` rendait le nombre d'octets lus, que ses 4 appelants ignorent. D'où le verdict côté
appelé (§2.2, retour 3) : une valeur écrite dans r0 et jamais relue avant `rts` est une valeur de
retour.

### 4.3 Constructeurs

201 constructeurs étaient d'abord rejetés : `this` revient par `mov.l @r15,r0` (rechargé de la pile).
Le suivi des emplacements de pile les a récupérés.

### 4.4 Fonctions écartées (7 372 des 11 411 candidates)

| Motif | Nombre |
|---|---|
| retour indéterminé (r0 registre de travail, pas d'appelant ou un seul) | 1 830 |
| paramètre opaque (ni déréférencé, ni usage entier, ni indice chez les appelants) | 1 765 |
| nom non C (`r11.libninja.a.njRotateX`… : illisible par le parseur de Ghidra et `check_types`) | 1 443 |
| registre suivant (entier ou flottant) fixé à tous les sites (paramètre non lu possible) | 981 |
| paramètre vivant à un appel indirect (transmis peut-être à une méthode virtuelle) | 597 |
| slot virtuel : arités différentes selon les implémentations | 236 |
| souche sans appelant direct (`rts; nop` hors vtable) | 178 |
| assistants du runtime à convention non standard | 116 |
| autres (`fschg` avec flottants, pile atypique, r0 utilisé mais non défini, `braf` non résolu, variadiques, accès `this` hors de `sizeof`…) | 226 |

Les 7 « accès `this` au-delà de `sizeof(Classe)` » (`TObjHexLine`, `TObjEneDf2Bringer_Eff_TpAbsorb1`,
`TLoadCtrl`, `THunterGuildSeqOnlineTask`) recoupent la dette de la phase 6 (doublons de noms de classe,
règle `ctor-init`) : ces fonctions n'ont pas reçu de `this`.

### 4.5 Limites connues des types

- `void *` domine (1 149 paramètres) : la structure pointée est rarement connue. Effet de bord
  mesuré : `*(param_1 + 0x24)` devient `*(int *)((int)arg1 + 0x24)`, d'où des **casts en plus**
  (§6). Typer ces pointeurs demande des structures (champs de `class-fields.csv` hors classes, types
  SDK) : piste pour une phase suivante.
- Un pointeur opaque transmis à une fonction en assembleur du SDK reste `int` quand rien ne le
  désigne comme pointeur (2 cas sur 139 dans la validation par noms décorés).
- `in_fr5` : Ghidra modélise mal FPSCR.SZ/PR (les `cVar = '\0'` du C exporté) et voit parfois un
  `double` dans fr4:fr5 ; maintenant que `njCnkSimpleDrawMotion(…, f32)` a un paramètre flottant, l'argument
  s'affiche comme `in_fr5`. C'est un artefact préexistant, pas un paramètre manquant (le flux ne lit
  pas fr5 dans ces fonctions).

## 5. Fusion et robustesse aux renommages

`gen_types.py` lit `symbols/analysis-signatures.csv` **par adresse** :

- le nom (colonne et nom dans le prototype) est remplacé par le nom courant : celui de
  `symbols/functions.csv`, ou, s'il n'est ni `USER_DEFINED` ni `IMPORTED`, celui de
  `symbols/function-names.csv` de la même passe (`name_functions.py` tourne avant `gen_types.py` dans
  `rebuild.sh`, et `ApplyFunctionNames` avant `ApplyTypes`) ; au moment de l'écriture, **12 noms** ont
  été mis à jour ainsi (renommages des lecteurs de la phase 7) ;
- une adresse qui n'est plus une fonction, ou dont le nom courant n'est pas un identificateur C, est
  écartée (compteur imprimé) ;
- une adresse déjà signée par newserv, `MANUAL_SIGNATURES` ou les opcodes de quête n'est jamais
  écrasée ;
- `proofs_lib.upgrade` s'applique comme aux autres lignes (une preuve promeut en `certain`).

Sortie : `analysis-signatures.csv: 4039 retenues, 0 deja signees (newserv/manual), 0 ecartees (adresse
ou nom), 12 noms mis a jour`, puis `signatures analysis probable 4039`, `signatures total: 4631`.
`gen_types.py --check` : identique.

`ApplyTypes.java` (changement minimal) : une ligne de provenance `analysis` ne renomme jamais la
fonction. Sans cela, un nom périmé du CSV aurait pu remplacer un nom `ANALYSIS` plus récent posé par
`ApplyFunctionNames`. Le prototype est appliqué avec `FunctionRenameOption.NO_CHANGE` comme avant.

## 6. Mesures (copie `build/ghidra-p7-4`)

Application : `ApplyTypes: signatures: 4631 appliquees, 0 noms renommes, 13 noms conserves, 0 sans
fonction, 0 illisibles, 0 echecs`. Puis export complet (`ExportDecomp`, 19 276 fonctions, 0 échec) et
comparaison avec l'export de la même copie avant application (`build/p7-us4/measure.py`).

| Indicateur | Avant | Après |
|---|---|---|
| lignes de `signatures.csv` (`typed`) | 592 | **4 631** |
| `param_N` dans les 4 039 fonctions signées | 8 890 | **0** |
| `in_r4`..`in_r7` dans les fonctions signées | 3 305 | **0** |
| prototypes varargs `(T *this, ...)` dans les fonctions signées | 2 955 | 9 (commentaires) |
| `in_r4`..`in_r7`, tout l'export | 6 923 | 3 909 |
| prototypes varargs, tout l'export | 5 597 | 2 635 |
| `param_N`, tout l'export | 119 942 | 112 304 |
| `undefinedN`, tout l'export | 66 262 | 62 496 |
| appels de fonctions signées non `void` **dont la valeur est utilisée** | 6 984 | **9 767** |
| appels de fonctions `void` dont la « valeur » est utilisée (faux) | 42 | 5 |
| lignes de C, tout l'export | 961 179 | 977 243 (+16 064) |
| casts, tout l'export | 123 887 | 131 820 (+7 933) |
| `extraout_*`, tout l'export | 5 778 | 7 906 |
| `in_fr4`..`in_fr11`, tout l'export | 1 269 | 1 604 |

Lecture : les paramètres anonymes disparaissent des fonctions signées, et **2 783 valeurs de retour
réapparaissent** chez les appelants. Les lignes en plus sont surtout du code que Ghidra supprimait comme
mort : avant, `TItemEffFlame_run_task` se lisait `rand(); rand(); rand(); TParticleCtrl_set_position(…)`
(`rand` supposée `void`) ; après, le calcul de la position à partir des trois tirages `rand()`
(position de l'entité lue en +0xDC, plus un décalage aléatoire) apparaît. Les casts et `extraout_*` en plus viennent de ce code révélé et des `void *` (§4.5) ; les
`in_fr*` en plus, de l'artefact FPSCR.

Note : dans une reconstruction complète, `ApplyTypes` typera encore `this` en `(T *this, ...)` sur les
méthodes non signées (5 555 avant ce chantier, dont 5 531 varargs) ; sur la copie de test, déjà
appliquée, le compteur affiche 2 609 méthodes sans nouvelle déclaration.

## 7. Familles

| Famille | Signatures |
|---|---|
| autres méthodes virtuelles (`run_task`, `render`, `render_shadows`, `vNN`) | 1 496 |
| destructeurs (`X * X_dtor(X * this, s16 flags)`) | 1 072 |
| SDK (Ninja, Shinobi, Kamui, son, Sofdec, modem, réseau) | 665 |
| constructeurs (`X * X_ctor(X * this, …)`) | 321 |
| fonctions nommées par lecture (`analysis-names.csv`) | 203 |
| autres fonctions nommées (pso-gc, propagation, newserv…) | 149 |
| méthodes par préfixe de classe (`this` déréférencé) | 121 |
| bibliothèque C (ISO C) | 13 |

Retours : `void` 2 024, `Classe *` 1 366 (dont `this`), `int` 523, `void *` 96, `f32` 21, autres 10.
Paramètres : `this` 2 967, `void *` 1 149, `s16` 1 079 (drapeaux de destructeur), `int` 611, `f32` 174,
`s32` 82, `f32 *` 60, `u32` 27, `char *` 26, pointeurs typés par propagation 10, `u16` 9, `u8` 1.
Appels directs : 201 fonctions ont au moins 20 sites, 277 de 5 à 19, 515 de 2 à 4, 381 un seul,
2 666 aucun (méthodes virtuelles, appelées par la vtable).

Confiance : toutes `probable` (une seule source, le code) ; aucune n'est promue par une preuve pour
l'instant (voir §3.2).
