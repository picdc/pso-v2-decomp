# 18 — Arborescence de sources navigable (phase 4, chantier US3)

_Rédigé le 2026-10-16 (tâches T010 et T011)._

> **Mise à jour phase 5** : le texte du jeu est désormais rangé **par unité de traduction**
> (`game/units/`, règle `translation-unit:`, règle `class-neighbor:` retirée). Voir
> [22-translation-units](22-translation-units.md). La description ci-dessous est celle de la
> phase 4 ; on la reproduit avec `--layout` et l'ancien `symbols/source-layout.csv`.

L'export Ghidra `build/decomp/` range les fonctions par bloc de 64 Kio (`8C01xxxx.c`…) : on
ne peut pas y chercher une classe ni une bibliothèque. Ce chantier produit une arborescence de
sources **non-matching** où chaque fonction est rangée une seule fois dans un fichier qui a un
sens : la classe qui la possède, la bibliothèque du SDK, l'îlot de code tiers, le runtime C++,
ou à défaut un module du jeu. Le code C est celui de Ghidra, inchangé. Seul le rangement est
nouveau.

- Outil : `tools/gen_sources.py` (déterministe, environ 1,2 s par génération et 3,3 s pour
  `--check`, qui génère deux fois).
- Règles : `symbols/source-layout.csv` (`pattern,target,reason`), appliquées par ordre de
  priorité.
- Sortie : `build/src/`, **non versionnée**, parce qu'elle contient du code dérivé du binaire
  de SEGA (constitution, principe I).

Tous les chiffres ci-dessous sortent de `python3 tools/gen_sources.py --check`, avec ces
entrées :

| Entrée | Contenu |
|---|---|
| `build/decomp/*.c` | 16 956 fonctions, 0 échec de décompilation |
| `symbols/functions.csv` | 16 956 fonctions (sha1 `ed4b0c24…`) |
| `symbols/sdk-matches.csv` | 4 056 correspondances exactes (sha1 `2742c0b7…`, chantier US1 encore en cours) |
| `symbols/method-names.csv`, `class-hierarchy.csv` | état du commit `bcf5189` |

## En bref

| Critère | Résultat |
|---|---|
| SC-004 : chaque fonction de l'export placée une seule fois | **16 956 / 16 956**, 0 doublon, 0 manquante |
| SC-004 : l'index résout 100 % des noms et des adresses | **16 956 lignes**, 0 ligne qui ne pointe pas sur sa fonction, 0 nom de `functions.csv` non résolu |
| SC-006 : deux générations identiques | sha1 de l'arborescence identique (`--check` [3]) |
| Fichiers produits (`.c`) | **1 624** |
| Fonctions du jeu rangées dans une classe | 7 197 sur 12 412 (**58,0 %**) |
| Fonctions du jeu rangées dans un module thématique | 616 (5,0 %) |
| Fonctions du jeu « non classées » (rangées par plage d'adresses) | 4 599 (**37,1 %**) |
| Toutes fonctions : placement justifié par une règle autre que l'adresse | 12 357 (72,9 %) |

## 1. Structure produite

```
build/src/
├── INDEX.md                    navigation : résumé, règles, arbre des classes, modules, bibliothèques
├── index.csv                   address,name,file,line,class,confidence (une ligne par fonction)
├── include/
│   ├── types.h                 agrégat de symbols/types/*.h (base, objects, [classes], commands, globals, …)
│   └── prototypes.h            prototype Ghidra de chaque fonction, par adresse, avec son fichier
├── game/
│   ├── classes/<Classe>.c      857 classes nommées
│   ├── classes/_unnamed/vt8C26XXXX.c   276 vtables sans nom de classe (pseudo-classes structurelles)
│   └── modules/                thématiques (quest_opcodes.c, subcommand_handlers.c…),
│                               plages 8CXXXXXX-8CYYYYYY.c, misc_8CXXxxxx.c, bloc 8C28xxxx.c
├── sdk/<bibliothèque>.c        ninja.c, shinobi.c, sofdec.c, modem.c, tcp.c, cri_adxs.c…
├── sdk/_unattributed/<A>__<B>.c fonctions anonymes du SDK entre deux bibliothèques différentes
├── third_party/                îlots SHC du texte du jeu : hitachi_libc.c, access_ppp_tcp.c,
│                               dricas_auth.c, shc_misc_8C23C698.c
└── runtime/MSLRuntimeDC.c      runtime C++ Metrowerks (docs/14-proofs.md)
```

Chaque fichier `.c` commence par un en-tête qui donne :
- les règles de `source-layout.csv` qui y ont placé des fonctions (numéro, motif, cible,
  raison, nombre de fonctions) ;
- pour une classe : chaque vtable, sa chaîne d'héritage, son constructeur, son destructeur,
  ainsi que la provenance et la confiance de la hiérarchie ;
- le nombre de fonctions, la plage d'adresses et la répartition des confiances de placement.

Suivent deux `#include` relatifs (`include/types.h`, `include/prototypes.h`), puis les
fonctions par adresse croissante. Chacune est précédée d'une ligne d'en-tête stable :

```
// 8C0102E4  TObjCollision_ctor  size 280  [10 ctor-dtor; probable; classe TObjCollision]
```

c'est-à-dire l'adresse, le nom de `functions.csv`, la taille, la règle, la confiance du
placement, et selon le cas la classe et la bibliothèque SDK. `index.csv` pointe exactement sur
cette ligne. Le contrôle [2] de `--check` le vérifie pour les 16 956 lignes.

La colonne `confidence` de `index.csv` est la **confiance du placement**, pas celle du nom :
- `certain`, `probable` ou `speculative` selon la règle (cf. § 2) ;
- vide pour une fonction « non classée », c'est-à-dire rangée seulement d'après son adresse.

## 2. Règles de placement

Les règles sont appliquées **règle par règle** : chaque règle voit les placements de toutes
les règles précédentes, et la première qui s'applique l'emporte. Une règle `block:` finale
range tout ce qui reste, si bien qu'aucune fonction ne peut rester sans fichier. L'ordre
ci-dessous est celui de `symbols/source-layout.csv`.

| # | Motif | Cible | Fonctions | Confiance du placement |
|---|---|---|---:|---|
| 01 | `range:8C18D360-8C18EF84` | `runtime/MSLRuntimeDC.c` | 49 | `certain` si nommée (preuve à l'octet), `probable` sinon |
| 02 | `range:8C12B44C-8C1306AE` | `third_party/hitachi_libc.c` | 105 | `certain` si correspondance SDK exacte, sinon `probable` |
| 03 | `range:8C1F3262-8C206350` | `third_party/access_ppp_tcp.c` | 540 | idem |
| 04 | `range:8C22F586-8C23A096` | `third_party/dricas_auth.c` | 244 | idem |
| 05 | `range:8C23C698-8C23FC86` | `third_party/shc_misc_8C23C698.c` | 100 | idem |
| 06 | `sdk-match:symbols/sdk-matches.csv` | `sdk/{library}.c` | 2 664 | `certain` |
| 07 | `name:^r\d+\.(lib\w+)\.a\.` | `sdk/{1}.c` | 96 | `probable` (signature CRC) |
| 08 | `sdk-neighbor:system;sdk_text` | `sdk/{library}.c` | 746 | `probable` ; `speculative` dans `sdk/_unattributed/` |
| 09 | `method:symbols/method-names.csv` | `game/classes/{class}.c` | 2 525 | confiance du nom de méthode |
| 10 | `ctor-dtor:symbols/class-hierarchy.csv` | `game/classes/{class}.c` | 930 | confiance de la hiérarchie |
| 11 | `class-prefix:` | `game/classes/{class}.c` | 2 271 | confiance du nom |
| 12 | `vtable-installer:symbols/vtables.csv` | `game/classes/{class}.c` | 63 | `probable` |
| 13–22 | `name:^sub6x…`, `^send_6x…`, `^cmd_…`, `^qop_`, `^area_`, `^text_tag_`, `^LockOn_`, `^(Player\|LocalPlayer)_`, `malloc9/free9`, `LoadBin*/LoadTexture*` | `game/modules/<thème>.c` | 616 | confiance du nom |
| 23 | `class-neighbor:` | `game/classes/{class}.c` | 1 405 | `speculative` |
| 24 | `thunk:` | fichier de classe de la cible | 3 | `probable` (ou `speculative` si la cible l'est) |
| 25 | `module-run:game_text;3` | `game/modules/{plage}.c` ou `misc_{bloc}.c` | 4 597 | vide (non classé) |
| 26 | `block:` | `game/modules/{bloc}.c` | 2 | vide (non classé) |

Détail des règles calculées :

- **`range:`** — bornes inclusives sur l'adresse d'entrée. Les îlots SHC viennent de
  [07-compiler](07-compiler.md), famille 3 (fonctions alignées sur 2, helpers Hitachi). Ils
  passent **avant** les règles SDK : un îlot est une suite contiguë de code lié ensemble, et on
  le garde entier. Ses fonctions reconnues comme membres du SDK (`ppp.elf.lib`,
  `sh4nlfzn.elf.lib`, `dmcast.elf.lib`…) y restent. Leur ligne d'en-tête indique alors
  « bibliothèque SDK ppp ».
- **`sdk-match:`** — `symbols/sdk-matches.csv` (chantier US1). Le nom de bibliothèque est
  normalisé (`ninja.elf.lib` → `ninja`, et `r11.libninja.a` → `ninja` pour la règle 07). Les
  deux sources tombent ainsi dans le même fichier. Si le fichier CSV n'existe pas, la règle ne
  place rien et la règle 07 prend le relais.
- **`sdk-neighbor:`** — pour chaque fonction encore libre des régions `system` et `sdk_text`
  de `memory-map.csv`, on cherche la plus proche fonction attribuée à une bibliothèque, avant
  et après. Si les deux sont de la même bibliothèque, la fonction y va (`probable`). Sinon, elle
  va dans `sdk/_unattributed/<avant>__<après>.c` (`speculative`) : 137 fonctions dans
  18 fichiers.
- **`method:`** — l'adresse est une entrée de vtable dans `method-names.csv`. La classe est
  celle de la colonne `class`. Une pseudo-classe `vt8C26XXXX` est remplacée par le nom de
  classe de la hiérarchie s'il existe.
- **`ctor-dtor:`** — l'adresse est le constructeur ou le destructeur d'une seule vtable de
  `class-hierarchy.csv`. Les colonnes `ctor` à plusieurs valeurs séparées par `;` sont prises
  en compte (`TObjPlayer` a 3 constructeurs).
- **`class-prefix:`** — le nom commence par `<Classe>_`. On prend le plus long préfixe
  parmi les classes de la hiérarchie, de `classes.csv` et de `method-names.csv`. Le nom peut
  aussi commencer par `vt8C26XXXX_` avec une vtable connue.
- **`vtable-installer:`** — la fonction contient l'adresse d'installation d'une seule classe
  (`vtables.csv`, colonne `installers`). C'est un constructeur ou un destructeur inline.
- **`class-neighbor:`** — fonction du texte du jeu encore libre, dont la plus proche voisine
  placée **avant** et la plus proche **après** sont dans le fichier de la même classe. Une
  voisine placée hors d'une classe (îlot, module thématique) coupe la recherche. Hypothèse :
  CodeWarrior émet les fonctions d'une unité de traduction dans l'ordre du source, donc une
  fonction prise entre deux méthodes de `X` appartient probablement au `.cpp` de `X` (fonction
  `static`, méthode non virtuelle). Ce n'est **pas vérifié**, d'où la confiance `speculative`.
  Ces séquences comptent de 1 à 34 fonctions (34 dans `TCameraCtrl`, en `8C0A1B74`).
- **`thunk:`** — `thunk_FUN_xxx` suit sa cible si celle-ci est dans un fichier de classe.
- **`module-run:game_text;3`** — le reste du texte du jeu est découpé en **plages
  maximales** de fonctions libres consécutives. Toute fonction déjà placée coupe la plage. Une
  plage d'au moins 3 fonctions donne un fichier `game/modules/<début>-<fin>.c`. Les plus
  courtes sont regroupées par bloc de 64 Kio dans `game/modules/misc_8CXXxxxx.c`, et leur ligne
  d'en-tête garde la plage d'origine (`plage courte 8C012E2C-8C012E2C`).
- **`block:`** — repli final : 2 fonctions de la zone de données (`8C28D390`, `8C28DB2E`).

## 3. Statistiques

Par catégorie (`INDEX.md`, § Résumé) :

| Catégorie | Fichiers | Fonctions | Octets |
|---|---:|---:|---:|
| `game/classes` | 857 | 5 811 | 816 520 |
| `game/classes/_unnamed` (vtables anonymes) | 276 | 1 386 | 191 186 |
| `game/modules` | 453 | 5 215 | 631 653 |
| `runtime` | 1 | 49 | 6 078 |
| `sdk` | 15 | 3 369 | 473 888 |
| `sdk/_unattributed` | 18 | 137 | 17 610 |
| `third_party` | 4 | 989 | 120 138 |
| **total** | **1 624** | **16 956** | **2 257 073** |

Modules du jeu :

| Sorte | Fichiers | Fonctions |
|---|---:|---:|
| thématiques (`quest_opcodes.c` 387, `subcommand_handlers.c` 148…) | 9 | 616 |
| plages d'au moins 3 fonctions | 406 | 4 276 |
| `misc_8CXXxxxx.c` (plages de 1 ou 2 fonctions) | 37 | 321 |
| bloc de données `8C28xxxx.c` | 1 | 2 |

Confiance des placements, sur les 16 956 fonctions : `certain` 4 012, `probable` 6 799,
`speculative` 1 546, non classé 4 599.

Plus gros fichiers : `sdk/modem.c` (679), `sdk/ninja.c` (674), `sdk/sofdec.c` (650),
`sdk/shinobi.c` (542), `third_party/access_ppp_tcp.c` (540), `game/modules/quest_opcodes.c`
(387).

## 4. Exemple de navigation

Trouver une fonction par son nom ou par son adresse :

```sh
$ grep -E ',get_player_by_id,|^8C0E7640,' build/src/index.csv
8C021EF8,get_player_by_id,game/modules/8C021EF8-8C02231C.c,15,,
8C0E7640,TItemObj_get_count,game/classes/TItemObject.c,114,TItemObject,speculative
$ less +114 build/src/game/classes/TItemObject.c
```

`8C0E7640` est l'une des trois fonctions recompilées à l'octet par `mwshc`
([11-mwshc-verification](11-mwshc-verification.md)). Elle porte le nom `TItemObj_…`, mais
aucune classe `TItemObj` n'est connue. Elle n'est donc rangée dans `TItemObject` que par la
règle de voisinage (`speculative`), parce qu'elle est prise entre deux méthodes de cette
classe.

Parcourir une classe : `INDEX.md` § Classes donne l'arbre d'héritage. On y lit par exemple
`TObject` → `vt8C26C7FC` → `vt8C26D6EC` → `TObjMotion` → `vt8C26D23C` → `TObjPlayer`. Chaque
nœud renvoie à son fichier et donne son nombre de fonctions. L'en-tête de
`game/classes/TObjPlayer.c` donne :

```
 * Classe : TObjPlayer
 *   vtable 8C26C83C  héritage : TObjPlayer : vt8C26D23C : TObjMotion : vt8C26D6EC : vt8C26C7FC : TObject
 *          ctor 8C01E920;8C01EF50;8C01F4F0  dtor 8C01FA18  (ctor-chain, certain)
 * 39 fonction(s), 8C019B08-8C1EB5B0, …
```

Parcourir une bibliothèque : `INDEX.md` § Bibliothèques SDK donne, pour chaque fichier, sa
plage d'adresses, son nombre de fonctions et combien sont nommées. Les prototypes de tout le
programme sont dans `include/prototypes.h`, avec le fichier de chaque fonction en commentaire.

## 5. Commandes

```sh
python3 tools/gen_sources.py            # génère build/src/ (≈ 1,2 s) et affiche les statistiques
python3 tools/gen_sources.py --check    # génère, contrôle, régénère dans build/src.check, compare ; code 0 ou 1
python3 tools/gen_sources.py --out DIR --decomp DIR   # autres répertoires
```

`--check` effectue trois contrôles :
1. **Placement unique.** On compte les blocs de fonction dans les fichiers générés. Le nombre
   de fonctions de l'export (relu directement dans `build/decomp/`), le nombre de blocs et le
   nombre d'adresses distinctes doivent être égaux, sans doublon.
2. **Index complet.** Chaque ligne de `index.csv` pointe, à `file:line`, sur la ligne d'en-tête
   de sa fonction (même adresse, même nom). Toutes les adresses de l'export y figurent, et tous
   les noms de `functions.csv` aussi.
3. **Déterminisme.** Une seconde génération dans `build/src.check` doit avoir le même sha1
   (noms de fichiers et contenus). Le répertoire est supprimé ensuite.

Prérequis : l'export complet `build/decomp/`, produit par l'étape 5 de `tools/rebuild.sh`. Le
script ne lit pas le projet Ghidra et n'écrit que dans `build/src/`.

## 6. Limites

- **37,1 % du code du jeu reste « non classé ».** Les fichiers de plage sont des
  approximations d'unités de traduction. Une plage peut couvrir plusieurs `.cpp`, et un même
  `.cpp` peut être coupé par une méthode mal attribuée. 321 fonctions isolées sont regroupées
  dans des `misc_*.c`.
- **La règle de voisinage (1 405 fonctions) n'est pas vérifiée.** Elle suppose que le texte
  respecte l'ordre des unités de traduction. Une méthode héritée et non redéfinie, placée dans
  la vtable d'une sous-classe, peut ainsi « attirer » des fonctions dans le mauvais fichier.
- **Une classe peut être éclatée.** `TObjPlayer` va de `8C019B08` à `8C1EB5B0`. Des méthodes
  attribuées par `method-names.csv` vivent loin du constructeur : méthode d'une autre unité de
  traduction, ou attribution de slot discutable. Le fichier de classe les réunit quand même.
- **Les bornes des îlots SHC sont approximatives** (première et dernière fonction mal
  alignée, [07-compiler](07-compiler.md)). Seule la borne de `shc_misc` a été avancée, de
  `8C23C6FA` à `8C23C698`, sur la foi d'une correspondance exacte (`cmInitContext`,
  `dmcast.elf.lib`). Des fonctions SHC alignées sur 4 juste avant ou après un îlot sont donc
  rangées dans un module du jeu.
- **Deux granularités de bibliothèque coexistent.** Les signatures CRC (`libsofdec`,
  `libsg_mwa64`) et les correspondances exactes (`sofdec`, `cri_adxs`, `sg_mw`) ne découpent
  pas le SDK de la même manière. Les 96 fonctions encore nommées seulement par CRC vont dans
  le fichier de leur bibliothèque CRC (`sdk/sofdec.c`, `sdk/sg_mwa64.c`…).
- **L'export peut être en retard sur `functions.csv`.** Un seul nom C diffère : `8C18E8E4`,
  `FUN_8c18e8e4` dans l'export et `abort_wrap` dans `functions.csv`. L'index et les en-têtes
  utilisent le nom de `functions.csv`, le corps C garde celui de l'export. Un nouvel export
  supprime l'écart.
- **Le code ne compile pas.** Ce sont les types Ghidra (`undefined4`), sans relation avec
  `include/types.h`. Les `#include` servent à la navigation (aller à la définition dans un
  éditeur), pas à la compilation. `include/prototypes.h` peut contenir des déclarations
  incompatibles pour un même nom C (par exemple les 6 `malloc9`).
- 1 149 adresses de `sdk-matches.csv` ne sont pas des débuts de fonction Ghidra. Elles ne
  sont pas placées, puisque l'arborescence ne contient que les fonctions de l'export. C'est
  le sujet du chantier US4 (bornes).

## 7. Impasses et corrections en cours de route

- **Thunks vers le SDK.** La première version de la règle `thunk:` suivait aussi les cibles
  du SDK. Le `thunk_FUN_8c397e52` du jeu (`8C04B740`) se retrouvait alors dans
  `sdk/libninja.c`. Un thunk du texte du jeu est du code du jeu : la règle ne suit plus que
  les cibles rangées dans une classe.
- **Plages qui enjambaient les îlots.** Au début, seules les fonctions de classe coupaient les
  plages. On obtenait alors `8C12B388-8C1307C4.c` de part et d'autre de la libc Hitachi.
  Désormais, toute fonction placée coupe la plage.
- **Plages d'une seule fonction.** Le découpage brut donnait 529 fichiers de plage, dont 111
  d'une seule fonction. Le seuil de 3 et les fichiers `misc_*` ramènent le nombre de fichiers
  à 406 plages et 37 `misc`.
- **Signatures SDK contre îlots.** Dans la première version, les noms SDK passaient avant les
  îlots, et `third_party/hitachi_libc.c` ne contenait alors aucune fonction nommée (toutes
  étaient parties dans `sdk/libsh4nlfzn.c`). L'ordre a été inversé pour garder chaque îlot
  entier.
- **Noms de bibliothèque.** `sdk-matches.csv` (`ninja.elf.lib`) et les signatures CRC
  (`r11.libninja.a`) nommaient différemment la même bibliothèque, ce qui produisait deux
  fichiers. On normalise désormais les deux vers `ninja`.
- **Constructeurs multiples.** La colonne `ctor` de `class-hierarchy.csv` peut contenir
  `8C01E920;8C01EF50;8C01F4F0`, ce qui faisait planter la première exécution. Les valeurs
  sont maintenant découpées sur `;`.

## 8. Pour mieux classer

1. **Plus de noms de classe sur les fonctions non virtuelles.** C'est le levier principal :
   chaque `<Classe>_xxx` supplémentaire passe par `class-prefix`. Les fabriques
   (`_create`) et les appelants de constructeurs sont déjà exploités (doc 12). Les appels
   `this`-relatifs (une fonction appelée avec le `r4` d'une méthode de `X` et qui lit les
   champs de `X`) pourraient être exploités avec `class-fields.csv` (chantier US2).
2. **Valider la règle de voisinage**, par exemple contre pso-gc. L'ordre des fonctions d'une
   même classe dans le binaire GameCube, quand il est connu, dirait si un `.cpp` reste contigu.
3. **Repérer les bornes d'unités de traduction** grâce aux données : les chaînes et les
   literal pools d'un `.cpp` sont souvent contigus en `.rodata`/`.data`. Une rupture dans
   l'ordre des données référencées couperait les plages.
4. **Affiner les îlots SHC** avec l'empreinte complète de `tools/compiler_fingerprint.py`
   (ordre de sauvegarde FP/GP, helpers `r1/r0`) appliquée fonction par fonction, au lieu des
   bornes par fonctions mal alignées.
5. **Unifier la nomenclature des bibliothèques** quand le chantier US1 aura remplacé les
   noms CRC restants par des correspondances exactes.
