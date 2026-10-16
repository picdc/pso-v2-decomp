# 17 — Layouts des classes (phase 4, chantier 2)

_2026-10-16. Tâches T006 à T009 de `specs/003-sdk-classes-sources/tasks.md` (US2, FR-006,
SC-003)._

Ce chantier donne aux classes du jeu des structures C dont chaque champ a une source, et type
`this` dans les méthodes. Il livre :

| Fichier | Rôle | Écrit |
|---|---|---|
| `tests/mwshc/tobject_size.cpp` | preuve : `sizeof(TObject)` = 0x20 sur DC (2 fonctions identiques à l'octet) | à la main |
| `tests/mwshc/xfail_tobject_1c.cpp` | contre-épreuve : un `TObject` de 0x1C octets ne correspond pas | à la main |
| `tools/class_layouts.py` | analyse SH-4 (flot de données), tailles, champs, dumps ; génération, `--check`, `--migrate` | |
| `symbols/class-fields.csv` | 6 047 champs sur 740 niveaux de classe | **généré** |
| `symbols/types/classes.h` | 1 097 structures (940 de taille connue, 157 ouvertes), 0,76 Mo | **généré** |
| `tools/ghidra/ApplyTypes.java` | lit `classes.h` s'il existe ; type `this` de toutes les méthodes `<Classe>_*` | modifié |

Tous les chiffres viennent des sorties de `class_layouts.py`, de `run_proofs.sh` et des journaux
Ghidra reproduits plus bas.

## Reproduire

```bash
python3 tools/class_layouts.py            # régénère class-fields.csv et classes.h (~7 s, déterministe)
python3 tools/class_layouts.py --stats    # idem + détail (tailles divergentes, chevauchements)
python3 tools/class_layouts.py --check    # 0 si à jour et si gcc -m32 valide 78 205 offsets/tailles
python3 tools/class_layouts.py --migrate DIR   # objects.h/globals.h migrés + classes.h cible dans DIR
tools/run_proofs.sh tests/mwshc/tobject_size.cpp tests/mwshc/xfail_tobject_1c.cpp
```

Entrées : `build/baserom.bin`, `symbols/functions.csv` (bornes des fonctions),
`symbols/class-hierarchy.csv`, `symbols/vtables.csv`, `symbols/function-names.csv`,
`symbols/method-names.csv`, `symbols/types/objects.h` et `globals.h`, et les 23 dumps de
`../pso-solo-enhancement/dumps/` (facultatifs : sans eux, pas de confiance `certain` venant des
dumps ni de champs « dump »).

## 1. L'en-tête `TObject` fait 0x20 octets sur DC

### Question

`objects.h` décrivait un `TObject` de 0x1C octets (pso-gc : `m_name`, `m_flags`, `m_id`,
`m_prev`, `m_next`, `m_up`, `m_down`, puis le vptr en +0x18, prouvé par `tobject.cpp`). Or la
phase 3 avait noté que chaque constructeur examiné écrit en +0x1E un `u16` égal à sa taille
d'allocation (docs/13-globals.md). Deux lectures possibles : un en-tête DC de 0x20 octets, ou un
champ que chaque classe dérivée déclare au même endroit.

### Faits

1. **`new TObject(parent)` alloue 0x20 octets.** Le constructeur de `TMainTask` (8C033498) crée
   les dix `TL_xx` par `THeap_heap_alloc(obj_heap, 0x20)` suivi de `TObject_ctor`, sans autre
   vtable. Sur les 1 406 appels `THeap_heap_alloc(obj_heap, N)` de l'export, aucun `N` n'est
   inférieur à 0x20.
2. **Aucune méthode de `TObject` n'écrit +0x1C/+0x1E.** Le constructeur 8C0330E4 (prouvé) ne les
   touche pas. Mais la fonction de débogage 8C033330 parcourt l'arbre des objets et affiche pour
   **chaque nœud** `"%5d %5d %s%s"` avec les `u16` +0x1C et +0x1E puis le nom : ce sont des membres
   de `TObject`, pas de chaque classe.
3. **+0x1C** n'est écrit, parmi les classes dérivées de `TObject`, que par
   `TMainTask::run_task` (8C03373C) : durée de `run_tasks` en microsecondes
   (`syTmrCountToMicro(syTmrDiffCount(t0, syTmrGetCount()))`). 8C011F00 l'affiche sous le libellé
   `"%06d : Exec Time"` pour `main_task`.
4. **+0x1E** est écrit par 713 constructeurs (749 écritures) avec une constante. Pour 569 classes
   elle est égale à la taille passée à `THeap_heap_alloc` avant le constructeur ; 2 divergent
   (§ 3.2). `main_task` y range en plus `"Disp Time"` (8C0337CC, affiché par 8C011F00). Dans les
   dumps, la valeur de `main_task`+0x1E change d'une capture à l'autre (0x7F27, 0x1568) : c'est
   bien la durée d'affichage pour cet objet-là.
5. **Les blocs de tas confirment les tailles** : pour 9 246 des 9 301 objets vivants des dumps
   dont la classe a une taille connue, le mot qui précède l'objet vaut `align16(taille + 8)`.
6. **Expérience `mwshc`** : CodeWarrior place le vptr à l'endroit où le premier virtuel est
   déclaré, pas en fin de classe. Une classe `{ 7 membres ; virtual ~A() ; u16 a, b; }` a son
   vptr en +0x18, `b` en +0x1E et `sizeof` = 0x20. Les deux `u16` peuvent donc appartenir à
   `TObject` sans déplacer le vptr prouvé.

### Preuve

`tests/mwshc/tobject_size.cpp` déclare `TObject` avec deux `unsigned short` après les virtuels
(`m_exec_time` +0x1C, `m_size` +0x1E) et recompile à l'identique, en `-O4` :

| Adresse | Fonction | Ce que la correspondance établit |
|---|---|---|
| 8C033498 | `TMainTask::TMainTask()` (560 octets) | `new TObject(this)` → `heap_alloc(0x20)` ×10 : `sizeof(TObject)` = 0x20 ; `m_size = sizeof(TMainTask)` = 0x20 : `TMainTask` n'a **aucun membre propre** ; `THeap` fait 0xC octets (`operator new(0xC)`) ; tas 0x60000 et 0x10000, alignement 16 |
| 8C03373C | `TMainTask::run_task()` (144 octets) | bascule du bit 0x08 des `TL_xx` selon `8C45CA48`/`8C45CA4C` ; `run_tasks()` ; `m_exec_time` (u16 +0x1C) = durée en µs |

La contre-épreuve `tests/mwshc/xfail_tobject_1c.cpp` déplace les deux `u16` dans `TMainTask`
(donc `TObject` = 0x1C) : le constructeur ne correspond plus, à 10 octets près
(`mov #28,r5` au lieu de `mov #32,r5`). Le reste de la preuve existante `tobject.cpp`
correspond encore 9/9 avec les deux membres ajoutés (vérifié sur une copie, non versionnée).

```text
$ tools/run_proofs.sh tests/mwshc/tobject_size.cpp tests/mwshc/xfail_tobject_1c.cpp
tests/mwshc/tobject_size.cpp             proof          OK (2/2 functions match)
tests/mwshc/xfail_tobject_1c.cpp         counter-proof  OK (fails as expected: 0/1 functions match)
```

### Décision

`TObject` fait **0x20 octets** sur DC : `name` +0, `flags` +4, `id` +6, `prev`/`next`/`up`/`down`
+8..+0x14, vptr +0x18, **`u16 exec_time` +0x1C**, **`u16 size` +0x1E**. Les deux noms décrivent
l'usage observé (débogage : durée d'exécution, taille de l'objet), confiance `certain` (preuve
`mwshc` + dumps). Conséquences :

- `TMainTask` = `TObject` sans membre (le `task_flags` u32 de `globals.h`, repris de pso-gc, est
  faux sur DC : c'est `exec_time` + `size`/« Disp Time ») ;
- toutes les structures qui commencent par `TObject obj; u8 _pad_001C[N]` doivent passer à
  `_pad_0020[N-4]` (§ 5).

Quatre lignes ajoutées à `symbols/proofs.csv` (8C033498 ×3, 8C03373C).

## 2. Méthode

### 2.1 Analyse SH-4 (`class_layouts.py`, classe `Analyzer`)

Un petit interprète abstrait par fonction, sans Ghidra :

- graphe des blocs depuis l'entrée (les pools de littéraux ne sont jamais décodés), créneaux de
  retard des `jsr`/`bsr`/`bra`/`bt.s`/`bf.s`/`rts` exécutés avant le saut ;
- valeurs abstraites par registre et par case de pile (`r15` suivi en relatif) : `this + k`,
  constante, résultat de `THeap_heap_alloc` (site), résultat d'appel, mot chargé depuis
  `this + k`, vtable et fonction virtuelle chargées par ce mot ;
- point fixe sur les entrées de blocs, rencontre = égalité sinon inconnu ; un appel efface
  `r0..r7`, `r8..r14` sont conservés ;
- chaque accès `@(disp,Rn)`, `@Rn`, `@(R0,Rn)`, `@-Rn`, `@Rn+` et `fmov.s` dont la base vaut
  `this + k` donne (offset, largeur, lecture/écriture, flottant, constante écrite) ; une lecture
  suivie de `extu.b/w` est non signée, une comparaison `cmp/gt|ge|pl|pz` la rend signée ;
- un mot `this + k` utilisé comme base est un pointeur ; s'il sert à un appel virtuel
  (`->+0x18` puis `jsr`), c'est un objet ; s'il reçoit le résultat d'un `new X` (allocation puis
  constructeur de `X`, ou fabrique `X_create`), son type est `X *` ;
- un constructeur appelé sur `this + k` (k > 0) signale un objet inclus.

Une fonction qui exécute `fschg` ne compte pas ses accès `fmov` (largeur 4 ou 8 inconnue).

### 2.2 Tailles

- **Allocation** : dans les 1 146 fonctions qui référencent `THeap_heap_alloc`, chaque site
  `heap_alloc(heap, N)` est relié au constructeur appelé sur son résultat, ou à la vtable écrite
  en +0x18 de l'objet (constructeur inline, cas `vt8C26C748`). 1 318 sites résolus.
- **+0x1E** : dernière constante `u16` écrite en +0x1E par le constructeur de la classe.
- 569 classes ont les deux sources égales, 266 n'ont que l'allocation, 119 que +0x1E. 2 divergent
  (§ 3.2). `sizeof` = l'allocation (la valeur majoritaire s'il y en a plusieurs).
- Une classe sans taille (abstraite, jamais allouée ni marquée) est **ouverte** : ses champs vont
  jusqu'au plus grand offset accédé par ses propres méthodes. 157 structures ouvertes, dont
  `vt8C26C7FC` (0x88) et `vt8C26D23C` (0x350) entre `TObject` et `TObjPlayer`.

### 2.3 Méthodes d'une classe

- slots des vtables : une fonction appartient à l'ancêtre **le plus haut** dont la vtable a la
  même fonction au même slot (elle en est héritée) ;
- noms `<Classe>_<x>` de `function-names.csv` et `method-names.csv` (sauf `_create*`) ;
- constructeurs de `class-hierarchy.csv` ;
- une fonction revendiquée par deux classes va à leur ancêtre commun.

Soit 5 049 fonctions dont `r4` est `this`.

### 2.4 Attribution des champs (héritage)

Un accès à l'offset `o` fait par une méthode de `C` appartient au niveau le plus haut de la chaîne
`TObject → … → C` dont la taille dépasse `o`. Ainsi `entity_flags` (+0x34, connu par
`TObjPlayer`) est un champ de `vt8C26C7FC`, la base commune des joueurs, ennemis et items ; et
`killer_entity_id` (+0x1B6) un champ de `vt8C26D23C`, base commune de `TObjPlayer` et
`TObjEnemy`. Accès écartés : 5 901 dans l'en-tête `TObject` (déjà prouvé), 45 hors de l'objet
(méthode mal attribuée ou `this` faux).

### 2.5 Typage d'un champ

| Indice | Type |
|---|---|
| un seul intervalle (offset, largeur) dans sa grappe | champ |
| `fmov.s` | `f32` (les copies par `mov.l` sont tolérées) |
| reçoit `new X` / `X_create` | `X *` (ancêtre commun si plusieurs) |
| appel virtuel au travers | `TObject *` |
| déréférencé | `void *` |
| sinon | `u8/u16/u32` ; `s*` si comparaison signée sans `extu` |
| plusieurs largeurs ou chevauchement | **union de fait** : `u8 _union_XXXX[n]`, non typée (9 cas) |
| constructeur appelé sur `this + k` | objet inclus de type `X` (2 cas, `TObject` dans des boss) |

Nom : `f_XXXX` (l'offset) sauf pour les champs repris de `objects.h` ; aucun nom n'est inventé.
Confiance : `probable` si au moins deux fonctions accèdent au champ ou si une constante y est
écrite, `speculative` sinon.

### 2.6 Dumps

Les objets vivants sont repérés par leur vtable en +0x18 et un en-tête `TObject` plausible
(18 697 objets, 188 classes). Puis :

- `f32` dont toutes les valeurs sont finies et pas toutes nulles → `certain` (338) ;
- pointeur dont toutes les valeurs non nulles sont en RAM → `certain` (50) ; 11 non confirmés
  (note « valeurs hors RAM ») ;
- **champ des dumps seuls** : mot aligné, non couvert par le code, dont toutes les valeurs non
  nulles (au moins 2) pointent vers des objets de vtable connue → `X *`, `probable` (99). Exemple :
  `TObjPlayer` +0xBD0/+0xBD4/+0xBD8/+0xBE4 pointent vers `TItemMag`, `TItemProArmor`,
  `TItemProShield` et une arme (`vt8C26E5CC`) : l'équipement porté.

### 2.7 Reprise de `objects.h`

Les champs écrits à la main de `TObjPlayer`, `TItem`, `TItemObj` (→ `TItemObject`), `TPlyItem`,
`TItemList`, `TLockOnCursor`, `TProtocol` sont recopiés dans le CSV avec leur source dans la note
(`objects.h <struct>: …`), au niveau de classe que donnent les tailles. Ils l'emportent sur un
champ de code au même endroit (provenance `objects.h+code`, confiance maximale des deux ; un type
différent est noté). Un champ de code qu'ils recouvrent est retiré.

## 3. Résultats

### 3.1 Chiffres (`python3 tools/class_layouts.py --stats`)

```text
class_layouts: fonctions appelant heap_alloc: 1146
class_layouts: sites d'allocation resolus (classe): 1318
class_layouts: classes: taille alloc = +0x1E: 569
class_layouts: classes: taille alloc != +0x1E: 2
class_layouts: classes: taille alloc seule: 266
class_layouts: classes: taille +0x1E seule: 119
class_layouts: methodes (fonctions avec this) analysees: 5049
class_layouts: dumps: f32 confirmes: 338
class_layouts: dumps: pointeurs confirmes: 50
class_layouts: dumps: pointeurs dumps seuls: 99
class_layouts: dumps: pointeurs non confirmes: 11
class_layouts: acces ecartes: en-tete TObject 5901, hors de l'objet 45
class_layouts: 6047 champs sur 740 niveaux de classe; confiance certain=408 probable=3656 speculative=1983; provenance code=5919 dump=99 mwshc-proof=10 objects.h=3 objects.h+code=16; unions de fait 9
class_layouts: classes.h: 1097 structures (940 avec sizeof, 157 ouvertes)
```

Types : 2 859 `u32`, 2 076 `f32`, 430 `u16`, 179 `u8`, 238 `void *`, 93 `TObject *`, 159
pointeurs vers une classe précise, 9 unions, 2 objets inclus.

### 3.2 Classes principales

`total` = champs de la classe et de ses ancêtres hors `TObject` (confiance c/p/s).

| Classe | sizeof (source) | propres | total | c / p / s | méthodes |
|---|---|---|---|---|---|
| `TObject` | 0x20 (preuve) | 10 | 10 | 10/0/0 | 22 |
| `vt8C26C7FC` | ouverte (0x88) | 28 | 38 | 13/25/0 | 11 |
| `vt8C26D6EC` | 0xE4 (alloc ×7) | 8 | 46 | 13/33/0 | 3 |
| `TObjMotion` | 0x134 (+0x1E) | 22 | 68 | 21/45/2 | 3 |
| `vt8C26D23C` | ouverte (0x350) | 93 | 161 | 40/113/8 | 75 |
| `TObjPlayer` | 0xC7C (alloc ×5 = +0x1E) | 96 | 257 | 65/178/14 | 35 |
| `TObjEnemy` | 0x390 (+0x1E) | 18 | 179 | 46/125/8 | 7 |
| `TObjEnemyCustom` | 0x3A8 (+0x1E) | 5 | 184 | 46/130/8 | 14 |
| `TItem` | 0x140 (+0x1E) | 16 | 62 | 14/42/6 | 35 |
| `TItemEquipBase` | 0x1D8 (+0x1E) | 28 | 90 | 14/70/6 | 18 |
| `TItemWpnSaber` | 0x234 (alloc = +0x1E) | 0 | 114 | 14/91/9 | 3 |
| `TItemObject` | 0x148 (alloc = +0x1E) | 3 | 65 | 15/44/6 | 10 |
| `TItemMag` | 0x228 (alloc = +0x1E) | 20 | 110 | 17/78/15 | 16 |
| `TItemProArmor` | 0x1E0 (+0x1E) | 5 | 95 | 14/75/6 | 7 |
| `TWindowCtrl` | 0xB8 (alloc = +0x1E) | 20 | 30 | 14/16/0 | 4 |
| `vt8C272C30` (base des fenêtres) | 0x68 (alloc) | 16 | 26 | 20/4/2 | 6 |
| `TWindowStatus` | 0x7C (alloc = +0x1E) | 0 | 26 | 20/4/2 | 4 |
| `TProtocol` | 0xB1D8 (alloc = +0x1E) | 87 | 116 | 11/96/9 | 94 |
| `TLockOnCursor` | 0x470 (alloc = +0x1E) | 26 | 36 | 13/23/0 | 4 |
| `TCameraCtrl` | 0xF8 (alloc = +0x1E) | 49 | 59 | 27/13/19 | 4 |

`TProtocol` : 0xB1D8 = `recv` (+0xB120) + 0xB8, ce qui confirme la table des callbacks de
`objects.h` par la taille d'allocation. `TWindowCtrl` : +0x30/+0x34/+0x44/+0x54 reçoivent
`new TWindowBreakIn`, `TWindowStatus`, `TWindowActionPalette`, `TWindowChat`.

Tailles divergentes (`--stats`) : `vt8C2753DC` (alloc 0x12C, +0x1E 0x24) et `vt8C27AE60`
(0x42C contre 0x40C). L'allocation est retenue ; ces deux classes ne sont pas examinées plus loin.

### 3.3 Effet dans Ghidra (copie `build/ghidra-p4-2`, état migré, § 6)

| Mesure sur l'export C (54 fichiers, 16 956 fonctions) | avant | après | écart |
|---|---|---|---|
| `this->` | 1 485 | 47 699 | **+46 214** |
| accès nommés `->nom` (hors `field_0x…`) | 4 950 | 52 010 | +47 060 |
| dont champs `f_XXXX` de `classes.h` | 0 | 41 041 | |
| `*(T *)(param_1 + 0x…)` (décalages bruts) | 38 092 | 21 301 | −16 791 |
| `this[…]` / `param_1[…]` | 13 904 | 5 456 | −8 448 |
| `field_0x…` (octets non décrits) | 939 | 1 874 | +935 |
| « Type propagation algorithm not settling » | 10 | 10 | 0 |

`this` est typé sur **4 859 méthodes** de 1 107 structures (journal `ApplyTypes`), toutes les
tailles annotées sont conformes dans Ghidra (1 170), 4 509 `_pad_`/`_union_` sont rendus
indéfinis. Objectif SC-003 (au moins 10 classes, +2 000 `this->champ`) atteint.

Exemple (`TWindowCtrl_ctor`, 8C0DCD10) :

```c
  TObject_ctor(this);
  (this->obj).vtable = (void **)&vtable_TWindowCtrl;
  (this->obj).name = PTR_s_TWindowCtrl_8c312ee8;
  (this->obj).size = 0xb8;
  ...
  this_01 = (TWindowBreakIn *)THeap_heap_alloc(obj_heap,0x68);
  if (this_01 != (TWindowBreakIn *)0x0) {
    TWindowBreakIn_ctor(this_01);
  }
  this->f_0030 = this_01;
```

## 4. Format de `classes.h`

- Une structure par classe dérivée de `TObject` (y compris les `vt8Cxxxxxx` sans nom, dont les
  méthodes s'appellent `vt8Cxxxxxx_vNN`). Chaque structure est **plate** : `TObject obj`, puis
  les champs de chaque niveau de sa chaîne, de la racine à elle. Les champs d'une classe qui a
  des sous-classes sont écrits une seule fois, dans une macro `FIELDS_<Classe>` qui couvre
  exactement ses octets `[sizeof(parent), sizeof(classe))` ; une structure enchaîne les macros de
  ses ancêtres. Ainsi `this->entity_flags` au lieu de `this->base.base.base.base.entity_flags`.
- Les octets inconnus sont des `_pad_XXXX`, les unions de fait des `_union_XXXX` ; `ApplyTypes`
  les rend indéfinis dans Ghidra (comme `ApplyGlobals` pour `globals.h`). Les commentaires dans
  les macros sont en `/* */` (un `//` couperait la continuation `\`).
- Un pointeur vers une classe qui n'a pas de structure ici (définie dans `globals.h`) devient
  `TObject *`, la classe réelle restant en commentaire.
- `// size 0xNN` sur la ligne `struct` = `sizeof` ; vérifié par `--check` (gcc `-m32`,
  `_Static_assert` de chaque offset, macros développées, et de chaque taille : 78 205 assertions,
  0 erreur) et par `ApplyTypes` dans Ghidra (le préprocesseur de Ghidra développe les macros).
- **Compatibilité** : les classes déjà définies dans `objects.h` ou `globals.h` ne sont pas
  répétées (pas de redéfinition : `--check` compile aussi `base.h + objects.h + classes.h +
  globals.h + commands.h`). Tant que `objects.h` déclare un `TObject` de 0x1C, chaque structure
  porte les deux `u16` +0x1C/+0x1E juste après `obj`.

## 5. Migration à faire par l'agent principal

`python3 tools/class_layouts.py --migrate DIR` écrit dans `DIR` les versions migrées de
`objects.h` et `globals.h`, copie `base.h`/`commands.h` et génère le `classes.h` cible ; il les
compile ensemble (74 915 assertions, 0 erreur). Contenu de la migration :

**`symbols/types/objects.h`**

1. `struct TObject { // size 0x1C` → `// size 0x20`, et ajouter après `vtable` :
   `/* 0x001C */ u16 exec_time;` et `/* 0x001E */ u16 size;` (sources : preuve
   `tobject_size.cpp`, voir CSV).
2. Retirer les définitions (et leur bloc de commentaire) de `TObjPlayer`, `TPlyItem`,
   `TItemList`, `TItem`, `TLockOnCursor`, `TProtocol` : elles sont générées dans `classes.h`
   avec tous leurs champs (repris dans le CSV avec leur source). Garder les déclarations
   anticipées `typedef struct X X;` du début du fichier, ainsi que `TItemObj` (utilisé par
   `signatures.csv`), `TLockOnEntry` et `TProtocolRecvHandlers`.
3. `TItemObj` : `/* 0x001C */ u8 _pad_001C[0xCC];` → `/* 0x0020 */ u8 _pad_0020[0xC8];`.

**`symbols/types/globals.h`**

4. Retirer `TMainTask`, `TWindowCtrl`, `TWindowMainMenu`, `TCameraCtrl`, `TRaderMapCore`,
   `TMapCsnCtrl`, `TItemDrop` (générées dans `classes.h` ; `TMainTask.task_flags` disparaît,
   voir § 1).

**Scripts** (une ligne chacun) :

5. `tools/ghidra/ApplyGlobals.java` : `PARSE = {"base.h", "objects.h", "classes.h", "globals.h"}`
   et `LOOKUP = {"globals.h", "classes.h", "objects.h", "base.h", "commands.h"}`. Sur un projet
   qui a déjà les anciens types `/globals.h/TWindowCtrl`… (pas sur une reconstruction complète),
   mettre `classes.h` en tête de `LOOKUP` ou supprimer ces types.
6. `tools/check_globals.py` : `HEADERS = ['base.h', 'objects.h', 'classes.h', 'globals.h']`.
7. `tools/check_types.py` : `HEADERS = ['base.h', 'objects.h', 'classes.h', 'commands.h']`.
8. `tools/rebuild.sh` : appeler `python3 tools/class_layouts.py --check` avec les autres
   validations.

Puis relancer `python3 tools/class_layouts.py` : `classes.h` inclut alors ces 13 classes
(1 110 structures) et les structures de base `TObject` n'ont plus la queue +0x1C/+0x1E.

Sans la migration, l'état versionné est cohérent : `ApplyTypes` lit `classes.h` (1 097
structures) à côté de l'ancien `objects.h`, et `ApplyGlobals` n'en a pas besoin (essai sur la
copie : 1 159 tailles conformes, `this` typé sur 4 859 méthodes, 0 échec). Avec la migration et
les changements 5 à 7 faits sur des copies, `check_types.py` et `check_globals.py` passent
(0 erreur).

## 6. Test sur la copie Ghidra

Sur `build/ghidra-p4-2` (copie de l'état de fin de phase 3), sans toucher à `build/ghidra` :

```bash
S=<scratchpad>
# avant : export en lecture seule (2 min 30)
/opt/ghidra/support/analyzeHeadless build/ghidra-p4-2 psov2 -process baserom.bin -noanalysis -readOnly \
  -scriptPath tools/ghidra -postScript ExportDecomp.java $S/before
# état migré + ApplyGlobals modifié (§ 5, point 5) dans $S/gscripts
python3 tools/class_layouts.py --migrate $S/mig
/opt/ghidra/support/analyzeHeadless build/ghidra-p4-2 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$S/gscripts;tools/ghidra" \
  -postScript ApplyTypes.java $S/mig $PWD/symbols/signatures.csv \
  -postScript ApplyGlobals.java $PWD/symbols/globals.csv $S/mig
# après
/opt/ghidra/support/analyzeHeadless build/ghidra-p4-2 psov2 -process baserom.bin -noanalysis -readOnly \
  -scriptPath tools/ghidra -postScript ExportDecomp.java $S/after
cat $S/after/*.c | grep -o "this->" | wc -l
```

Journal de l'application :

```text
ApplyTypes: en-tetes analyses: 1325 structures, 3 unions, 10 typedefs
ApplyTypes: tailles annotees conformes dans Ghidra: 1170, divergentes: 0
ApplyTypes: 4509 champs _pad_/_union_ de classes.h rendus indefinis
ApplyTypes: signatures: 592 appliquees, 0 noms renommes, 1 noms conserves ...
ApplyTypes: this type sur 4859 methodes (1107 structures), ...; 0 echecs
ApplyGlobals: globals.h: 9 types copies dans /globals.h; tailles annotees conformes: 5, divergentes: 0
ApplyGlobals: 46 appliques {certain=29, probable=17}, 0 ignores {}
ExportDecomp: 16956 decompiled, 0 failed, 54 files
```

Les chiffres avant/après sont au § 3.3.

## 7. Impasses et limites

- **Tout aplatir sans macro** : 3,9 Mo et 73 000 lignes de `classes.h` (chaque classe recopie les
  champs de tous ses ancêtres), refusé.
- **Imbriquer les bases** (`vt8C26D23C base;` en tête de `TObjPlayer`, une base par niveau nommé
  ou à au moins 3 sous-classes) : 0,59 Mo, mais des chemins `(p->base).base.base.base.obj.vtable`
  et surtout **1 431 fonctions** où le décompilateur abandonne (« Type propagation algorithm not
  settling », 1 420 d'entre elles avec `.base.base`), contre 10 avant. Mesuré sur la copie,
  puis abandonné pour les structures plates à macros (10 avertissements, comme avant).
- **Champs de tableau** : `this + 0x38 + i*4` (index variable) n'est pas suivi ; ces tableaux
  restent des `_pad_` ou un seul champ à l'offset de base.
- **Classes ouvertes** : la taille d'une classe abstraite n'est connue que par le plus grand
  offset accédé par ses méthodes. Un champ d'une classe dérivée en dessous de cette borne lui est
  attribué ; c'est une approximation (les accès des méthodes de la classe abstraite sont, eux,
  sûrs).
- **Signe** : sans `extu` ni comparaison, un `u16`/`u8` est non signé par défaut (note « signe
  indéterminé »).
- **Noms** : seuls les champs de `objects.h` ont un nom (29) ; les autres sont `f_XXXX`. Les noms
  repris à un niveau ancêtre gardent leur sens côté joueur (`client_id` en +0x20 de
  `vt8C26C7FC` est l'identifiant d'entité pour un ennemi).
- **`main_task`** : la seule instance de `TMainTask` (statique) ne vérifie pas +0x1E = taille,
  normal (Disp Time). Les objets de vtable `TObject` des dumps sont souvent des objets détruits
  (vtable remise à `TObject` par la chaîne des destructeurs) : exclus des vérifications de taille.
- **Classes hors `TObject`** (`vt8C26C9D0`…, vptr en +0x20 ou +0x18 sans en-tête) : non traitées.
