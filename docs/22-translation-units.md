# 22 — Unités de traduction du texte du jeu (phase 5, chantier US3)

_Rédigé le 2026-10-16 (tâches T008 à T010)._

Le linker range les fichiers objets bout à bout. Il garde le même ordre dans `.text` et dans
chaque section de données. Ce chantier reconstitue ces fichiers objets, c'est-à-dire les unités
de traduction (UT, un `.cpp` par unité), à partir des indices qui survivent à l'édition de
liens. L'arborescence `build/src/` a désormais **un fichier par unité**.

- Outil : `tools/translation_units.py` (déterministe, environ 2,5 s, sans Ghidra) écrit
  `symbols/translation-units.csv`.
- Le générateur `tools/gen_sources.py` lit ce fichier par une nouvelle règle
  `translation-unit:` (règle 24 de `symbols/source-layout.csv`).
- Tous les chiffres de ce document sortent de `python3 tools/translation_units.py --validate`
  et de `python3 tools/gen_sources.py --check`.

## En bref

| Critère | Avant (`8b34b4e`) | Après |
|---|---:|---:|
| Code du jeu rangé seulement par plage d'adresses (SC-003, objectif < 20 %) | 5 157 / 13 300 (**38,8 %**) | 1 127 / 13 300 (**8,5 %**) |
| Fonctions du jeu dans une unité étayée par des indices | — | 12 173 (91,5 %) |
| `gen_sources.py --check` : placement unique, index complet, déterminisme | OK | **OK** (19 276 fonctions) |
| Fichiers `.c` du jeu (`game/`) | 1 617 (classes + modules) | 1 288 (945 unités + 343 trous) |

`symbols/translation-units.csv` contient 1 318 lignes. Les plages sont disjointes et couvrent
`game_text` et `sinit_text` :

| Sorte de ligne | Lignes | Fonctions | `evidence` |
|---|---:|---:|---|
| unité étayée par des intervalles d'indices | 909 | 12 112 | `pool=…;class=…;data=…` (nombre d'indices de chaque sorte) |
| fonction attribuée isolée (classe ou thème, aucun indice d'unité) | 36 | 36 | `attr=class` / `attr=theme` |
| initialiseur statique rattaché à une unité | 25 | 25 | `sinit=<score>` |
| trou : texte sans indice entre deux unités | 343 | 1 127 | `gap` (ou `gap;sinit`) |
| îlot SHC ou runtime MSL (repris de `source-layout.csv`, inchangé) | 5 | 1 192 | `island` |

Confiance (colonne `confidence`) : `probable` pour 796 unités (11 530 fonctions), parce
qu'elles ont un pool de chaînes ou au moins 3 indices forts. `speculative` pour 113 unités,
36 fonctions isolées et les 25 initialiseurs. Vide pour les trous. Toutes les lignes portent
`provenance=heuristic:translation_units`, sauf les îlots (`source-layout`).

## 1. Indices

Chaque indice est un **intervalle de texte qui doit tenir dans une seule UT**, parce que le
texte d'un objet est contigu. On manipule des indices dans la suite ordonnée des fonctions du
texte du jeu, hors îlots et hors fonctions rangées dans le SDK.

| Indice | Définition | Forte / faible | Intervalles |
|---|---|---|---:|
| `pool` | **Pool de chaînes.** CodeWarrior adresse toutes les chaînes littérales d'une UT par une base (`@stringBase0`) plus un déplacement. Deux fonctions qui chargent la même base sont dans la même UT. Deux bases différentes signifient deux UT. Détection : littéral de pool qui pointe sur un début de chaîne, d'où la fonction calcule au moins une autre chaîne par `add`. Résultat : 227 bases en 226 groupes | forte | 301 |
| `class` | Deux fonctions consécutives de la même classe, à 64 fonctions au plus. La classe vient des règles 09 à 12 de `gen_sources` (slot de vtable, ctor/dtor, préfixe, installeur) | forte | 4 612 |
| `theme` | Idem pour les règles thématiques `name:` (`qop_`, `sub6x…`, `area_`…) | forte | 555 |
| `vtable` | Fonctions qui chargent la même adresse de vtable, à 32 fonctions au plus | forte | 1 238 |
| `data` | Mot de données (`.rodata/.data` `8C28FB30–8C34D000`, vtables, `.bss`) dont **tous** les utilisateurs du programme, SDK compris, sont des fonctions du jeu situées dans une fenêtre de 32 fonctions, et au plus 12 : une variable `static` du fichier | faible | 3 018 |
| `call` | Fonction appelée dont tous les appelants (12 au plus) sont dans une fenêtre de 32 fonctions autour d'elle : un helper `static` | faible | 5 073 |
| `order` | Dans une même section, deux mots de données locaux voisins dont l'ordre est l'inverse de celui de leurs premiers utilisateurs. Entre deux UT, l'ordre des données suit celui du texte, donc une inversion soude le texte entre les deux utilisateurs | faible | 717 |

Indices de **coupure** :

- **Deux pools différents** : entre le dernier utilisateur d'un pool et le premier
  utilisateur du suivant, on coupe là où le moins d'intervalles traversent. Cela donne
  220 coupes. Les 5 autres frontières entre pools tombaient déjà sur un îlot.
- **Coupe faible** : une position que ne traverse aucun intervalle fort et au plus un
  intervalle faible (684 coupes). L'intervalle faible coupé est abandonné. La validation V1
  justifie ce seuil : les indices faibles se trompent dans 1,5 à 4 % des cas testables.
- **Îlots** : une UT ne traverse pas un îlot SHC ou le runtime MSL (5 coupes).

Les unités sont les composantes connexes des intervalles conservés. Une fonction qui n'est
couverte par aucun intervalle reste seule si elle est attribuée (`attr`). Sinon elle rejoint
les fonctions voisines dans le même cas pour former un **trou** (`gap`). Ces trous sont la
seule part du code encore rangée « par plage d'adresses ».

**Initialiseurs statiques** (`sinit_text`, 41 fonctions listées par `__sinit_table`) :
il y en a un par UT qui a des objets globaux, dans l'ordre de l'édition de liens. Chaque
initialiseur vote pour l'unité de ses appelés (+1) et pour l'unité des données qui ne servent
qu'à une seule unité (+2). On retient ensuite l'affectation de score maximal **dont les unités
sont strictement croissantes** (plus longue sous-suite croissante pondérée : un initialiseur
par unité, dans l'ordre de la table). Un initialiseur rattaché va dans le fichier de son unité
(ligne `sinit=…` de même nom). Les autres sont des trous.

**Nom d'une unité** : sa classe nommée dominante, sinon la pseudo-classe `vt8C…` dominante,
puis le thème dominant, puis `str_<première chaîne du pool>`, et à défaut `unit`. Un nom
porté par plusieurs unités reçoit le suffixe `_<adresse de début>`. Au total : 163 unités
nommées `vt8C…`, 17 `str_…` et 75 `unit_…`.

## 2. Validation (`--validate`)

**[V0] Ordre des fichiers.** Les seuls noms de fichiers source du binaire sont dans l'îlot
ACCESS : `custom\emb_misc.c`, `custom\main0.c`, `custom\pk_drv.c`, `kernel\ppp.c`,
`pppcon\pppapi.c`, `pppcon\pppcon.c`, `tcppapi\tcppapi.c`. Leurs chaînes (`8C2EC2E8` →
`8C2EC9A4`) et leurs utilisateurs (`8C1FC2A0` → `8C2043EE`) sont dans le même ordre. C'est
l'hypothèse de départ : l'ordre des objets est le même dans le texte et dans les données.
Vérification ponctuelle, faite avec `sh4feat.Image.literal_refs`.

**[V1] Précision de chaque indice contre les pools.** On prend les pools comme vérité de
terrain (un pool = une UT). Un intervalle qui reste dans l'étendue d'un pool est juste. Un
intervalle qui va d'un pool au suivant est faux. Les autres ne sont pas testables.

| Indice | justes | faux | non testables | précision |
|---|---:|---:|---:|---:|
| class | 480 | 0 | 4 132 | 1,000 |
| theme | 79 | 0 | 476 | 1,000 |
| vtable | 68 | 0 | 1 170 | 1,000 |
| data | 366 | 16 | 2 636 | 0,958 |
| call | 535 | 8 | 4 530 | 0,985 |
| order | 85 | 2 | 630 | 0,977 |

**[V2] Validation croisée sans l'indice pool.** On refait la segmentation sans les pools :
**205 des 225 frontières entre pools sont retrouvées (91,1 %)**, et 6 pools sur 226 sont
coupés à tort (10 coupes). C'est la meilleure estimation du rappel des frontières dans les
zones sans chaînes. Environ une frontière sur onze y manque, donc certaines unités réunissent
probablement deux UT. Les paramètres (fenêtre 32, classe 64, 12 utilisateurs au plus) ont été
choisis sur cette mesure parmi 10 combinaisons. V2 n'est donc pas totalement indépendante.

| fenêtre / classe / max | trous | frontières retrouvées | pools coupés |
|---|---:|---:|---:|
| 16 / 32 / 6 | 13,7 % | 93,3 % | 17 |
| 24 / 64 / 12 | 9,6 % | 91,6 % | 9 |
| **32 / 64 / 12** (retenu) | **8,5 %** | **91,1 %** | **6** |
| 48 / 64 / 12 | 7,0 % | 88,0 % | 3 |
| 48 / 128 / 12 | 6,5 % | 83,1 % | 3 |

**[V3] Classes et hiérarchie.**
- 853 des 857 classes nommées par slot de vtable ou ctor/dtor tiennent dans une seule unité
  (99,5 %). C'est en partie une conséquence de l'indice `class`. Les 4 exceptions :
  `TObject`, `TLoadCtrl`, `THunterGuildSeqOnlineTask` et `TFogCtrl`, chacune répartie sur
  deux unités. Ce sont des méthodes héritées, ou des classes coupées par un pool.
- Sur 918 paires de classes réunies dans une même unité, 62,2 % ont un ancêtre commun sous
  `TObject`. Le témoin, deux classes voisines de part et d'autre d'une frontière, n'en a que
  45,2 % (360 / 797). Les unités regroupent donc plutôt des familles, par exemple
  `TObjEneMe3Shinowa` + `…Mirage` + `…Real`, ou `TBoss1Dragon` et ses effets.

**[V4] Ordre des données.** On regarde les mots propres à une seule unité, voisins en
mémoire (moins de 0x400 octets d'écart) mais appartenant à deux unités différentes. L'ordre
des unités doit y être respecté :

| Section | mots propres | même unité | ordre respecté | inversés |
|---|---:|---:|---:|---:|
| rodata/data | 3 369 | 2 341 | 939 | 37 (1,1 %) |
| vtables | 1 116 | 330 | 753 | 32 (2,9 %), dont 25 entre unités consécutives |
| bss | 1 435 | 1 062 | 318 | 13 (0,9 %) |

Les inversions entre unités consécutives (25 pour les vtables) signalent probablement une UT
coupée en deux, par exemple par une coupe faible.

**[V5] Initialiseurs statiques.** Sur 41 initialiseurs, 29 ont une unité candidate. 25 sont
rattachés en respectant l'ordre de `__sinit_table`, dont 23 sur leur candidate la mieux
notée. 4 sont écartés par l'ordre : par exemple `8C28EBF0` vote pour l'unité de
`TBoss4DarkFalz` (`8C1AD40C`), mais il suit les initialiseurs de `TBoss4Type2` et
`TBoss4Type1`. La suite des unités rattachées est croissante sur tout le texte (`8C011214` →
`8C25E87C`), ce qui confirme que la table suit l'ordre de l'édition de liens.

## 3. Intégration dans `gen_sources.py`

- **Nouvelle règle 24 `translation-unit:symbols/translation-units.csv` → `game/units/{unit}.c`.**
  - Une fonction encore libre dans une unité étayée y est placée, confiance `speculative`.
    Il y en a 5 741.
  - Une fonction libre dans un trou va dans `game/units/_gaps/<début>-<fin>.c`, sans
    confiance : c'est le « non classé ».
  - Les 6 432 fonctions du jeu déjà placées (classes, thèmes) sont **regroupées dans le
    fichier de leur unité**. Elles gardent leur règle, leur classe et leur confiance, donc la
    colonne `class` d'`index.csv` et la ligne d'en-tête de chaque fonction ne changent pas.
- La règle `class-neighbor:` (voisinage d'une classe, `speculative`) est **retirée** :
  l'unité de traduction la remplace. Une fonction prise entre deux méthodes de `X` est dans
  le `.cpp` de `X`, sans être pour autant une méthode de `X`.
- `module-run:` et `block:` restent comme replis. Ils ne placent rien quand le CSV existe.
  Sans le CSV, la règle 24 ne place rien et on retrouve l'ancien découpage.
- **En-tête des fichiers d'unité** : la ligne du CSV (plage, indices, confiance, note), son
  initialiseur statique, puis chaque classe présente avec sa vtable, sa chaîne d'héritage et
  son ctor/dtor.
- **`INDEX.md`** :
  - l'arbre des classes renvoie au fichier principal de chaque classe, et aux autres fichiers
    s'il y en a (`TObjPlayer` : `TObjPlayer.c` 36, plus 1 fonction dans deux autres unités) ;
  - un tableau des unités donne la plage, les fonctions, les fonctions nommées, les classes,
    les indices et la confiance ;
  - la liste des trous ;
  - les thèmes, avec les unités où ils sont répartis : par exemple `sub6x…` est réparti dans
    les unités des classes qui traitent ces sous-commandes.
- **`--layout FICHIER`** : on peut générer avec d'autres règles. C'est ainsi qu'on mesure
  l'« avant ».
- **Statistiques** : `jeu : … classes / thèmes / unité de traduction seule / non classé (plages)`.

## 4. Impasses et limites

- **Padding et alignement** : sans valeur. Le cœur aligne chaque fonction sur 4 octets avec
  au plus un demi-mot nul ([07-compiler](07-compiler.md)). Aucune rupture d'alignement ne
  marque un début d'objet.
- **Chaînes isolées comme preuve de même UT** : la première version reliait deux fonctions
  qui référencent la même chaîne. Des chaînes « partagées » à grande distance sont en fait des
  tableaux `char[]` globaux (`PSO______SYS` en `8C325298`, `password` dans le `.bss`). Ces
  liens soudaient tout le programme. On ne garde que les **bases de pool** (adressage base +
  déplacement).
- **Composantes brutes sans coupes** : avec les intervalles seuls (première version), il
  restait 537 fonctions de trou, mais de très grosses unités. Une unité de 282 fonctions
  autour de `8C1E7C88` tenait par 228 intervalles `call`, et une unité `TBoss2Joint` mêlait
  `TItemWpnSpreadGunB` et `TQuestThread`. Les coupes par pool et les coupes faibles corrigent
  l'essentiel.
- **Ordre des vtables dans une UT** : il n'est pas systématique. Des vtables sont émises dans
  l'ordre inverse des constructeurs (`8C26C6A0`→`8C26C764`), d'autres dans l'ordre
  (`TItemWpn*`, `TQuadSprite*`). Une montée de l'ordre des vtables ne prouve donc pas une
  frontière. On s'en sert seulement comme colle (inversions, indice `order`).
- **Sections de données inconnues** : `8C28FB30–8C34D000` contient au moins deux sections
  ordonnées l'une après l'autre (rupture vers `8C2EDB30`). Le `.bss` en contient plusieurs,
  entrelacées avec les données du SDK. V4 ne compare donc que des voisins à moins de 0x400
  octets, et on n'a pas tenté de découper les sections.
- **Noms de fichiers** : on n'en trouve que dans l'îlot ACCESS et dans le SDK
  (`custom\os.c`, `custom\tcp_disp.c`). Aucun pour le code CodeWarrior du jeu.
- **Projet PAL** : la documentation publique de `finalbillybong/pso_ver2_dc_decomp` ne décrit
  pas de découpage en objets. Ses « modules » contiennent à peu près une fonction chacun
  (7 475 fonctions dans 7 391 modules). Rien n'est réutilisable ici.
- **Limites** :
  - environ 9 % des frontières manquent (V2), donc certaines unités sont des fusions ;
  - 75 unités n'ont ni classe ni chaîne (`unit_…`) ;
  - les 36 fonctions `attr` isolées sont rangées seules, faute de mieux ;
  - les fonctions SDK reconnues dans le texte du jeu restent dans `sdk/`, même quand leur
    adresse tombe dans une unité.

## 5. Commandes

```sh
python3 tools/translation_units.py              # écrit symbols/translation-units.csv + statistiques
python3 tools/translation_units.py --stats      # statistiques seules (CSV non écrit)
python3 tools/translation_units.py --validate   # + validations V1-V5
python3 tools/gen_sources.py --check            # arborescence par unité ; contrôles [1]-[3]
# mesure « avant » : anciennes règles avec le générateur actuel
git show 8b34b4e:symbols/source-layout.csv > /tmp/layout-old.csv
python3 tools/gen_sources.py --layout /tmp/layout-old.csv --out /tmp/src-old   # non classé 38,8 %
```

`translation_units.py` lit `build/baserom.bin` (via `tools/sh4feat.py`), `symbols/functions.csv`
et les fichiers de symboles déjà lus par `gen_sources.py`. Il réutilise les règles
d'attribution de `gen_sources.place`, sauf `class-neighbor`, `translation-unit`, `module-run`
et `block`. Dans le pipeline, il doit tourner **avant** `gen_sources.py` et après la mise à
jour des noms et des classes. `tools/rebuild.sh` n'est pas modifié par ce chantier.
