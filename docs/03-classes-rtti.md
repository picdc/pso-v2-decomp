# 03 — Classes C++, noms RTTI et vtables

_Mis à jour le 2026-10-16._

PSO est écrit en C++. Son framework d'objets (`TObject`, `TMainTask`…) est
commun à toutes les versions, de DC à BB. C'est le meilleur levier pour
nommer massivement les fonctions.

## Ce qu'on sait du layout

D'après pso-gc (`include/pso/TObject.h`), vérifié sur DC :

| Offset | Champ |
|---|---|
| +0x00 | `const char *m_name`, le nom de la classe (`"TObjPlayer"`) |
| +0x04 | `u16 m_flags`, `u16 m_id` |
| +0x08 / +0x0C | `m_prev` / `m_next` (frères) |
| +0x10 / +0x14 | `m_up` (parent) / `m_down` (premier enfant) |
| +0x18 | pointeur de vtable |

Une vtable DC commence par **deux mots nuls**, suivis des méthodes. Les
quatre premiers slots de `TObject` sont, dans l'ordre de pso-gc :
`~TObject` (dtor), `run_task`, `render`, `render_shadows`. La vtable de
`TObject` elle-même est en `0x8C26CAA4` (5 slots).

## Étape 1 : appariement nom ↔ vtable par les dumps (`tools/find_classes.py`)

**Échec d'abord.** La première idée était statique : un constructeur
chargerait côte à côte les littéraux « adresse du nom » et « adresse de la
vtable ». Résultat : 2 classes sur ~1 000. En regardant le constructeur de
`TObjPlayer` (vtable chargée en `8C01E944`), on voit qu'il appelle d'abord le
constructeur parent (`8C043774`) et installe sa vtable, mais le nom ne
figure pas dans ses littéraux. Il vient de l'appelant ou du parent.

**Méthode retenue : les dumps.** Le heap des 23 dumps contient des milliers
d'objets vivants. Pour chaque mot qui pointe vers une chaîne `"T…"`, on lit
le mot à +0x18 et, si c'est une vtable, on compte le couple (nom, vtable).

Subtilité : un objet libéré garde souvent la vtable d'une **classe
parente**. En C++, le destructeur réinstalle la vtable du parent avant
d'appeler le destructeur parent. Pour un même nom, on voit donc parfois
plusieurs vtables. Règle de choix :

1. on prend la vtable la plus longue (une classe dérivée a au moins autant de
   slots que sa base) ;
2. à longueur égale, celle qui apparaît sous le moins de noms différents
   (`TObject` apparaît sous des dizaines de noms) ;
3. puis la majorité.

Les autres vtables sont conservées dans la colonne `stale_vtables` comme
indices de hiérarchie (ce sont des ancêtres).

Résultat : **185 classes** appariées (`symbols/classes.csv`), dont 37 qui
n'ont que la vtable de `TObject`. Ce sont des `TObject` « nus » nommés à la
création, ou des classes vues uniquement après destruction.

## Étape 2 : inventaire statique de toutes les vtables (`tools/find_vtables.py`)

Une vtable candidate est une adresse alignée avec deux mots nuls, suivie d'au
moins 2 pointeurs de code, **et chargée par du code** via
`mov.l @(disp,PC),Rn`, comme le font les constructeurs et destructeurs.

Résultat : **1 150 vtables**, presque toutes entre `0x8C26C000` et
`0x8C28E000` (le `.rodata` du jeu), dont 149 ont un nom issu de l'étape 1
(`symbols/vtables.csv`). La colonne `installers` liste les instructions qui
chargent la vtable : ce sont les constructeurs et destructeurs de la classe.

## Étape 3 : nommage des méthodes dans Ghidra (`tools/ghidra/ApplyVtables.java`)

- Chaque vtable est labellisée `vtable_<Classe>`, ou `vtable_vt<ADDR>` si
  la classe est inconnue.
- Chaque méthode reçoit un commentaire listant tous les (classe, slot) qui
  la référencent.
- Une fonction encore anonyme est renommée `<Propriétaire>_vNN`. Le
  propriétaire est la vtable **la plus courte** parmi celles qui la
  contiennent : une méthode héritée sans redéfinition est ainsi attribuée à
  la classe la plus basse. Pour les classes dérivées de `TObject`, les
  slots 0 à 3 deviennent `_dtor`, `_run_task`, `_render` et
  `_render_shadows`.
- Les noms venant des notes newserv ou de nos sessions RE ne sont jamais
  écrasés.

## Pistes pour nommer les ~1 000 vtables restantes

- **Constructeurs** : la colonne `installers` donne le constructeur. Il
  faut comprendre d'où vient le nom passé à `TObject::TObject`, en
  décompilant le constructeur de `TObjPlayer` et son appelant (`8C043774`),
  puis généraliser (probablement un littéral chargé par l'appelant ou par un
  constructeur intermédiaire).
- **Hiérarchie** : le destructeur d'une classe réinstalle la vtable de son
  parent. En suivant les `installers` de chaque destructeur, on reconstruit
  l'arbre d'héritage complet sans dump.
- **Nouveaux dumps** dans d'autres zones (cf. [00-tools](00-tools.md)).
- **Recoupement BB** : `newserv/notes/psobb/` et le dump Ghidra de
  `psobb.exe` utilisent les mêmes noms de classes.
