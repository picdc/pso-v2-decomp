# 34 — Pointeurs typés dans les prototypes inférés (phase 8, US4)

_Rédigé le 2026-10-17. Tâche T007 de `specs/007-reading-at-scale/tasks.md`._

La phase 7 ([30](30-signatures.md)) a inféré 4 499 prototypes par analyse de flux SH-4, mais
**1 372 paramètres** y restaient `void *` (et 115 retours) : l'analyse savait qu'il s'agissait d'un
pointeur, pas de ce qu'il désignait. Ce chantier remplace un `void *` par `T *` quand le type pointé
est **établi par le graphe d'appels**, jamais par la seule forme des accès.

| | Avant | Après |
|---|---|---|
| paramètres `void *` dans `symbols/analysis-signatures.csv` | 1 372 | **1 030** (**342 typés**) |
| retours `void *` (bonus) | 115 | 103 (**12 typés**) |
| prototypes modifiés | | 332 |
| `check_types.py` | 0 erreur | **0 erreur** |

L'objectif SC-004 (≥ 400) **n'est pas atteint** : 342. Le §5 explique où sont les 1 030 restants et
pourquoi les règles ne permettent pas d'aller plus loin sans inventer de types.

## 1. Fichiers

| Fichier | Rôle |
|---|---|
| `tools/signatures/pointers.py` | nouveau : analyse des valeurs typées, règles (a) (b) (c), point fixe |
| `tools/signatures/synth.py` | appelle `pointers.Refiner` après la synthèse, écrit `build/signatures/pointers.csv` |
| `symbols/analysis-signatures.csv`, `symbols/signatures.csv` | régénérés (`infer_signatures.py`, `gen_types.py`) |
| `tools/check_types.py` | **changement minimal** : `globals.h` ajouté à `HEADERS` (types connus des signatures) |
| `tools/ghidra/ApplyTypes.java` | **changement minimal** : `globals.h` ajouté aux en-têtes analysés avant d'appliquer les signatures |

`ApplyGlobals.java` recopie ensuite `/globals.h` (REPLACE), comme avant. Sans ces deux lignes, un
prototype `BattleRules *` aurait été illisible pour `check_types` et pour Ghidra : c'est le prix des
42 paramètres `BattleRules *` et des 4 `THeapNode *`.

`build/signatures/pointers.csv` liste chaque candidat (`address,name,what,verdict`) : le type retenu,
ou `void * (motif)` pour un conflit ou un refus par la règle (c).

## 2. Règles

Un paramètre `void *` (registre rK de F) devient `T *` si :

- **(a)** **tous** les sites d'appel directs de F passent dans rK une valeur de type `T *` connu ;
  la constante 0 (NULL) est neutre ;
- **ou (b)** F passe rK tel quel à un appelé dont le paramètre est `T *`, **ou le range tel quel
  dans un champ typé `T *`** d'un pointeur typé (ou dans une globale `T *`) — extension de (b) :
  la destination déclare le type de la valeur, comme un paramètre ;
- **et dans tous les cas (c)** : chaque accès de F via rK reste dans `sizeof(T)` (ou dans les champs
  déclarés d'une classe ouverte, « fields up to 0xNN ») et tombe sur un champ de T de même largeur
  et de même genre (un accès flottant sur un champ entier est refusé ; un `mov.l` sur un champ `f32`
  est admis, c'est une copie), ou sur des octets dont la disposition est inconnue (`_pad_`, tableaux).

Contraintes de (a) et (b) réunies : T doit être tel que chaque type passé par un appelant soit T ou une
sous-classe de T (relation de `class-hierarchy.csv`, toute classe de `classes.h` dérivant de
`TObject`), et que T soit le type (ou une sous-classe du type) de chaque destination. Quand les
appelants passent des **classes sœurs** (`TPhotonEstlla`, `TPhotonFarlla`…), T est leur plus proche
ancêtre commun, s'il passe (c). Deux types incompatibles : `void *` reste (**conflit**).

Même règles pour un retour `void *` : (a) l'origine de r0 à chaque `rts`, (b) les appelants passent r0
à un paramètre `T *` ou le rangent dans un champ `T *`, (c) les accès des appelants via r0.

### 2.1 Valeurs de type connu

| Origine (dans l'appelant) | Type |
|---|---|
| paramètre de l'appelant déjà typé (`this` d'une méthode, prototype newserv/manuel/synthétisé) | son type |
| `this` d'une méthode sans prototype : fonction d'une vtable (classe la plus générale dont la vtable la contient) ou nom `<Classe>_<suffixe>` (même règle que `synth.class_of`, accès dans `sizeof`) | la classe |
| retour d'une fonction typée | son type |
| chargement `mov.l @(d,Rm)` d'un champ pointeur typé de `classes.h`/`objects.h`/`globals.h`, Rm de type connu | type du champ |
| globale de `symbols/globals.csv` (`T *`, `T *[N]` même à indice variable, objet `T` dont on passe l'adresse) | T |
| adresse d'une chaîne C de l'image | `char` |
| `&this->champ` (`paramètre+d`) d'un objet typé, champ scalaire de `base.h` | `f32`, `u32`, `u16`, `u8` |
| objet local sur la pile passé ailleurs à un paramètre `T *` d'un prototype (constructeur…) | T |

Les pointeurs vers un scalaire (`f32 *` des vecteurs et couleurs, `char *` des chaînes, `u32 *`) sont
des types de `base.h`, déjà utilisés par la phase 7 (`f32 *` des vecteurs) ; leur règle (c) exige que
chaque accès ait la largeur du scalaire et un décalage multiple de cette largeur.

### 2.2 Analyse des valeurs chargées

`flow.py` note toute valeur chargée de la mémoire comme inconnue (`L`). `pointers.py` réanalyse
chaque fonction avec `TypedAnalyzer` (sous-classe de `flow.Analyzer`) qui étiquette le mot chargé par
son adresse : `('M', base, d)` (champ d'une valeur connue), `('G', adresse)` (globale),
`('GA', base)` (élément d'un tableau global). Il relève aussi les rangements d'une valeur connue
(`mov.l Rv,@(d,Rb)`) et la cible des appels indirects. `flow.pkl`, l'arité et le reste de l'inférence
ne changent pas : les 4 499 prototypes ont la même arité et le même retour qu'avant.

### 2.3 Point fixe sans auto-justification

Les nœuds sont les paramètres `void *` émis **et** les paramètres et retours des fonctions sans
prototype (types « internes », jamais écrits dans le CSV, mais utilisables comme valeur connue :
5 383 au point fixe). Deux propagations séparées :

1. **(a) vers l'avant** : ensemble des types qui peuvent entrer dans chaque nœud, réunion sur tous
   les sites ; une origine inconnue, ou une fonction **sans aucun site d'appel direct** (appelée par
   pointeur ou par vtable), **empoisonne** le nœud. Ensembles croissants : terminaison garantie.
2. **(b) vers l'arrière** : type exigé par les destinations (paramètres, champs), y compris le type
   exigé d'un nœud appelé. Il ne dépend jamais des ensembles de (a).

Un nœud empoisonné mais dont le type est exigé par (b) entre ensuite dans (a) avec ce type. Une
première version laissait (b) s'appuyer sur la résolution complète de l'appelé : une période 2 est
apparue (`TObjDFRecover_create` ↔ `TObjDFRecover_ctor`, `TObject` ↔ `TBoss4Type2`), le type de
l'un justifiant celui de l'autre. La séparation l'a supprimée : point fixe en **5 rondes**.

### 2.4 Renommage des classes

Les structures viennent de `classes.h` du **passage précédent** ; les noms de classe de
`class-hierarchy.csv` du passage courant. Une structure de `classes.h` n'est utilisable que si
`class-hierarchy.csv` donne **encore le même nom à sa vtable** (classe nommée, ou `vt` + vtable pour
une classe anonyme). Si `vt8C26F70C` est devenue `TObjBoss1Rock`, le nom figure dans l'ancien
`classes.h` (lu par `check_types.py`, qui tourne avant `class_layouts.py`) mais plus dans le nouveau
(lu par `ApplyTypes.java`) : aucun des deux noms n'est valable pour les deux. Le paramètre reste donc
`void *` pendant ce passage et est typé au suivant, avec un `classes.h` cohérent. Le nombre de
classes ainsi écartées est imprimé (`0` au moment de l'écriture). Le résultat ne dépend pas du texte
de l'export Ghidra : il lit `functions.csv`, `classes.h`, `globals.csv`, les en-têtes et le code.

## 3. Résultats

### 3.1 Par règle

| | (a) tous les appelants | (b) destination typée seule | total |
|---|---|---|---|
| paramètres | 289 | 53 | **342** |
| retours | 6 | 6 | **12** |

Par type (paramètres et retours) : `TObject *` 164 (essentiellement le `parent` des constructeurs,
établi par `TObject_ctor(TObject *this, TObject *parent)` qui range la valeur dans `TObject.up` et
la passe à `TObject_set_parent`), `BattleRules *` 42, `f32 *` 21, `TObjPlayer *` 15, `char *` 13,
`TObjEneDD_ST *` 9, `u32 *` 7, puis 56 autres classes. 4 seulement sont dans le SDK.

Exemple de note :

```
r5 TObject * (pointeur type): (a) tous les appelants (1 sites): TObject; (b) passe a
TObject_ctor(r5 TObject *); (c) aucun acces direct
```

### 3.2 Conflits et refus (29)

- **(c) accès hors de `sizeof(T)`** (le plus fréquent) : le plus proche ancêtre commun des appelants
  est `TObject` mais la fonction lit au-delà de 0x20 (`TBoss3VoloptP01_ctor` lit son parent en +0x2C,
  `entity_collide_with_enemies`, `enemy_acquire_target_player`…) : l'objet est une sous-classe
  que les appelants ne précisent pas. **Le type est retiré** (cas limite de la spec).
- **(c) largeur ou genre incompatible** : `TObjPlayer_init_8C01FF68` lit un mot en +0xC00 où
  `classes.h` déclare un `u16` ; `player_attack_init` lit un flottant là où le champ est `u16` ;
  `TCameraBehaiv_ctor` reçoit `&champ u32` mais y lit des flottants (champ typé `u32` faute d'accès
  flottant connu).
- **(c) `THeapNode`** : `THeap_ctor`, `LoadBinModel`… reçoivent d'une globale `THeapNode *` mais
  lisent au-delà de 8 octets : refus.
- **conflits de type** : `f32`/`u32` (vecteur passé tantôt par un champ `f32`, tantôt par un champ
  `u32`) ; `THeap_heap_alloc` (retour) rangé dans des champs de 250 classes différentes ;
  `get_entity_by_id` (retour) passé à `TObjPlayer`, `TObjEneDD_ST`, `vt8C26D23C`…

### 3.3 Contrôle contre les sources recompilées (`tests/mwshc`)

24 paramètres typés ont une source qui recompile à l'octet. **Aucune contradiction** :

- 21 sont exactement le type de la source (`TObject *parent` des constructeurs, `TObject_ctor`,
  `TObject_set_parent`, `TObjTagChallenge::create(TObject *parent)`…, `this` de
  `TObjEneDD::init`) ;
- 3 sont compatibles : `TItemObjectTV_ctor(…, TObjPlayer *)` et `TObjTailsTailsMove_ctor(…,
  TObjPlayer *)` où la source déclare un type local au test (`ItemUser`, `Tails`, sous-classes de
  `TObject`) ; `countdown_tick(u32 *)` où la source déclare une petite structure `{u32; s32}` (le
  pointeur est `&this->champ u32` de l'appelant).

## 4. Effet sur le C exporté

Copie `build/ghidra-p8-5` (état de fin de phase 7) : export avant, application de
`ApplyTypes.java` (modifié) + `ApplyGlobals.java`, export après (`ExportDecomp`, 19 334 fonctions,
0 échec) ; comptes par `build/p8-us5/measure.py` (non versionné). Application :
`ApplyTypes: signatures: 5091 appliquees, … 0 illisibles, 0 echecs` ; `tailles annotees conformes
dans Ghidra: 1234, divergentes: 0` (avec `globals.h`) ; `ApplyGlobals: 399 appliques`.

| Indicateur | 332 fonctions typées | leurs 1 207 appelants | tout l'export |
|---|---|---|---|
| casts | 3 381 → **2 355** (−1 026) | 15 840 → 14 672 (−1 168) | 142 930 → 139 035 (−3 895) |
| dont `(int)` | 1 602 → 1 103 (−499) | 4 639 → 4 325 (−314) | 37 788 → 36 879 (−909) |
| `undefinedN` | 883 → 532 (−351) | 5 908 → 5 404 (−504) | 60 326 → 59 065 (−1 261) |
| accès `->` | 3 867 → **4 594** (+727) | 17 649 → 18 836 (+1 187) | 73 751 → 76 468 (+2 717) |
| `void *` (code et commentaires) | 1 525 → 1 783 | 2 475 → 1 936 (−539) | 14 898 → 14 106 (−792) |
| `param_N` | 0 → 0 | 5 952 → 5 982 | 108 950 → 109 012 |

Lecture : dans les fonctions typées, `*(int *)((int)arg2 + 0x14)` devient `arg2->down`
(`TObject_set_parent(TObject *this, TObject *arg2)`) : un millier de casts en moins, 727 accès
nommés en plus. Le `void *` qui augmente dans ces fonctions vient des **commentaires** : la note
dit « r5 TObject * (void * avant typage) » et, sur une copie déjà appliquée, `ApplyTypes` ajoute la
nouvelle note sous l'ancienne (une reconstruction complète n'a qu'une note). Réserve : la copie
date de la fin de phase 7, l'écart « tout l'export » inclut donc aussi les champs (+408) et globales
(+213) des autres chantiers ; les colonnes « fonctions typées » et « appelants » en dépendent moins.

## 5. Pourquoi pas 400 : les 1 030 `void *` restants

- **488 sont dans le SDK** (Ninja, Sofdec, ADX, Shinobi…) : leurs structures (`NJS_*`, poignées des
  bibliothèques) n'existent dans aucun en-tête ; seules 4 ont été typées (chaînes, globales).
- Dans le jeu, les 546 restants ont au moins une origine qui ne porte pas de type (comptage par
  nœud ; un nœud peut en avoir plusieurs) :

  | Origine bloquante | nœuds |
  |---|---|
  | adresse sur la pile (objet ou vecteur local jamais passé à un prototype typé) | 165 |
  | `this+d` dont le champ n'est pas un scalaire typé (zone `_pad_`, tableau, sous-objet) | 162 |
  | valeur chargée inconnue (tableau à indice variable, base fusionnée, octet…) | 149 |
  | fonction sans appel direct sur le chemin (rappel par pointeur, état d'automate) | 124 |
  | constante de l'image hors `globals.csv` (tables, objets statiques) | 95 |
  | champ chargé non typé (`u32 f_XXXX`, `void *`) | 64 |
  | méthode virtuelle (pas de site direct) | 53 |
  | globale non typée | 45 |

- La règle (a) est « tous les appelants » : `THeap_heap_alloc` (1 419 sites), `snd_play_se` (706),
  `TParticleCtrl_create` (270)… ont presque tous leurs sites typés, sauf quelques-uns.

## 6. Impasses

- **Dévirtualisation des appels indirects** (rappels rangés dans un champ, slots de vtable) : 647
  appels virtuels ont une base typée, mais 2 271 appels indirects ont une cible inconnue ; on ne peut
  donc pas prouver qu'une fonction n'est appelée que par les sites vus. Abandonné (la règle (a)
  serait devenue « les appelants qu'on voit »).
- **Unification des slots virtuels** (une implémentation impose son type à toutes) : implémentée,
  aucun gain (0 paramètre), retirée.
- **Bases fusionnées** (`{this, retour}` chargé ensemble) : étiquettes multiples, aucun gain.
- **Objets locaux typés par (b)** : +1 seulement ; les locaux sont des vecteurs passés au SDK.
- **`data.h`** : aucun paramètre de plus ; non ajouté aux en-têtes des signatures.
- Le typage structurel (« les accès ressemblent à `TObjPlayer` ») est exclu par principe : aucun type
  n'est inventé, aucun n'est choisi sur la forme seule.

## 7. Régénérer

```bash
python3 tools/infer_signatures.py           # ≈ 140 s (dont ≈ 40 s pour pointers.py)
python3 tools/infer_signatures.py --check   # identique ; vérifié avec PYTHONHASHSEED=1 et 12345
python3 tools/gen_types.py && python3 tools/check_types.py
```

Interactions avec les autres chantiers (point fixe) : le résultat dépend de `classes.h` (types des
champs, venant du chantier des champs et de `field_names.py`), de `globals.csv`/`globals.h`
(chantier des globales) et des noms de `functions.csv` (préfixes de classe). Un champ nouvellement
typé `T *` ou une nouvelle globale typée ajoute des valeurs connues au passage suivant ; la
propagation est monotone en (a) : plus de types connus ne retire un type que par un conflit ou
par (c), ce qui est voulu.
