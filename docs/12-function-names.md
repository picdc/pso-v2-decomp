# 12 — Noms des fonctions non virtuelles (chantier US1 de la phase 3)

_Rédigé le 2026-10-16 (tâches T002 à T005)._

Les phases 1 et 2 ont nommé les méthodes virtuelles, à partir des vtables, de pso-gc et des
signatures du SDK. Il restait 9 420 fonctions anonymes (`FUN_…`, 57 %), presque toutes non
virtuelles. Ce chantier leur donne des noms qui décrivent leur rôle, chacun justifié par un
indice vérifiable dans l'image. Les outils sont :

- `tools/name_functions.py`, qui écrit `symbols/function-names.csv` (déterministe, environ
  11 s) ;
- `tools/ghidra/ApplyFunctionNames.java`, qui applique ce fichier à Ghidra (règles 1 à 4 du
  contrat de la phase 2).

Tous les chiffres de ce document sortent de ces deux scripts et de `tools/coverage.py`. Les
commandes sont données au § 8.

## En bref

| Mesure (copie `build/ghidra-p3-1`, critère de `tools/coverage.py`) | Avant | Après |
|---|---|---|
| Fonctions | 16 407 | **16 949** (+542 créées) |
| Fonctions nommées | 6 987 (42,6 %) | **7 760 (45,8 %)** |
| Octets couverts par un nom | 37,2 % | **39,3 %** |
| Noms sémantiques | 4 496 | **5 269 (+773)** |
| Noms structurels (`X_vNN`, `vtXXXX_…`) | 2 491 | 2 491 |

- **821 entrées** dans `symbols/function-names.csv` : 294 `certain`, 479 `probable` et 48
  `speculative` (commentaire seulement).
- **773 noms appliqués** : 231 fonctions `FUN_` renommées, et 542 fonctions que Ghidra n'avait
  pas créées. Ce sont surtout des fabriques atteintes seulement par une table de données. Le
  script les crée.
- **Aucun nom structurel** : chaque nom dit ce que fait la fonction (`TObjEneBm5Wolf_create`,
  `ADXF_Tell`, `area_forest01_init`, `text_tag_hero_name`).
- Échantillon publié `--sample 20 --seed 2026` : **20/20 cohérents** (§ 6).
- Contrôles : le script est déterministe (deux exécutions donnent le même fichier). Son
  résultat est un **point fixe** : relancé sur le `functions.csv` exporté après application, il
  redonne un fichier identique. L'application est **idempotente** : une seconde passe donne
  0 nom appliqué, 0 fonction créée, 0 commentaire ajouté.

Critères de la spécification :
- SC-001 : 45,8 % > 45 %. **Atteint.**
- SC-002 : +773 noms sémantiques. **Atteint**, mais lire la nuance du § 7.
- SC-003 : 20/20 ≥ 18/20. **Atteint.**

## 1. Où sont les fonctions anonymes, et pourquoi Ghidra en rate

Un premier relevé, fait avec `tools/sh4feat.py` sur les 9 420 `FUN_`, montre que peu d'entre
elles contiennent un indice direct :

- 553 référencent une chaîne. La plupart sont des noms de fichiers (`bm_ene_bm5_wolf_a.bml`),
  des formats ou des noms de classe, pas des noms de fonctions.
- 444 appellent un constructeur connu (`symbols/class-hierarchy.csv`).

En revanche, **741 chargements d'adresse de constructeur se trouvent dans du code qu'aucune
fonction Ghidra ne couvre**. Ghidra ne crée pas de fonction pour du code atteint seulement par
une table de pointeurs. C'est le cas de presque toutes les fabriques d'objets, d'ennemis et
d'armes. Par exemple, `8C0104A0` (fabrique de `TObjCollision`, type d'objet 0x0009) n'existe
pas dans `symbols/functions.csv`. C'est pourtant l'adresse que donne newserv pour 2OEF.

Le script trouve donc lui-même ces débuts de fonction (`Code.add`, `discover_*`). Il part de
l'instruction `mov.l @(disp,PC)` qui charge l'adresse du constructeur, ou d'une chaîne
nommante, et remonte jusqu'au premier prologue (`sts.l pr` ou `mov.l Rm,@-r15`, comme dans
`tools/class_hierarchy.py`) qui suit la fin de la fonction précédente : un `rts`, un `jmp` ou un
`bra` suivi de son delay slot, puis le literal pool et le bourrage. Le début n'est retenu que
si le code atteignable depuis lui, par descente récursive, couvre le chargement. Les débuts
retenus par les tables (§ 2) sont lus directement dans les tables. Au total, 607 débuts sont
trouvés. On ne garde que ceux qui reçoivent un nom applicable : 542.

**Point fixe.** L'étendue d'une fonction candidate est calculée par descente récursive
(`linear_extent`). Elle ne dépend donc pas de la présence de la fonction dans Ghidra. Une
fonction est candidate si elle est absente de Ghidra, anonyme, ou si elle porte un nom
`ANALYSIS` qu'aucun autre fichier de symboles n'explique : c'est alors un nom posé par une
exécution précédente du script. Les autres fichiers sont `method-names.csv`, les
ctor/dtor de `class-hierarchy.csv`, `signatures.csv` et les fichiers de labels. Les débuts
trouvés mais non nommés sont retirés, et les sources sont relancées jusqu'à stabilité (une
itération). Sans ces précautions, la deuxième reconstruction différait d'une ligne : un
littéral vers une fonction nouvellement créée était compté comme un appel par `sh4feat`.

## 2. Règles par source

Les sources sont appliquées dans l'ordre de confiance décroissante. Une adresse déjà nommée par
une source n'est pas reprise par la suivante. Chaque ligne du CSV porte sa source
(`table:…`, `global:…`, `ctor:…`, `string:…`, `callee:…`), sa provenance, sa confiance et une
note qui dit quoi vérifier.

| Provenance | Règle | certain | probable | speculative | Erreurs sur échantillon |
|---|---|---|---|---|---|
| `create-table` | fabrique d'une table de création d'objets ou d'ennemis → `<Classe>_create` | 250 | 11 | 0 | 0/8 |
| `data-ref` | table des zones (`area_<zone>_init`/`_release`, `area_dispatch_*`), tables de balises de texte (`text_tag_<balise>`) | 0 | 53 | 0 | 0/8 |
| `ctor-caller` | fabrique pure : allocation et constructeur d'une seule classe → `<Classe>_create` | 0 | 327 | 38 | 0/8 (1 faux positif avant la règle « pure », cf. § 5) |
| `string` | message d'erreur ou de debug qui nomme sa propre fonction | 0 | 78 | 10 | 0/8 |
| `callgraph` | enveloppe triviale → `<cible>_wrap` | 44 | 10 | 0 | 0/8 |
| **total** | | **294** | **479** | **48** | **0/40** |

La dernière colonne vient de `--sample 8 --seed 2026 --per-source`. Chaque nom tiré a été relu
dans le C ou le désassemblage. Le taux d'erreur estimé est faible, sans être nul : 40 tirages
ne permettent pas de garantir mieux que quelques pour cent.

### 2.1 `create-table` : tables de création d'objets et d'ennemis (T003)

**Format.** Chaque entrée fait 16 octets : `{u32 type, code *create, f32 distance, u32 drapeaux}`.
La table se termine par une entrée de type `0xFFFF` dont le pointeur est nul. Le script les
cherche dans `.data` (`find_creation_tables`) : il trouve 35 tables, 939 entrées et 264
fabriques distinctes. Les 17 tables d'objets et les 18 tables d'ennemis sont indexées par le
numéro de zone, au moyen de deux tableaux de 18 pointeurs : `8C2F7920` pour les objets et
`8C2FA308` pour les ennemis (§ 4).

**Nom.** C'est le nom du type d'objet ou d'ennemi chez newserv
(`../pso-solo-enhancement/newserv/notes/dat-constructor-tables.txt`, 4ᵉ colonne = 2OEF). On ne
retient un nom newserv que si l'adresse que newserv donne pour 2OEF est exactement celle de
l'entrée.

**Confiance.**
- `certain` (250) si le code confirme la classe par l'un de ces indices : le constructeur appelé
  (`class-hierarchy.csv`), la vtable installée par un constructeur inliné, ou la chaîne
  `g_<Classe>_name` rangée dans `m_name` (cf. [05](05-class-hierarchy.md) § 1). Exemple :
  `8C1200DC` alloue un `TObjControl`, puis un objet dont il installe la vtable avant d'écrire
  le pointeur vers `"TObjNpcMaleFat"`. Le type 0x000B s'appelle `TObjNpcMaleFat` chez newserv.
- `probable` (11) si newserv est seul : constructeur appelé générique (`TObjEnemyCustom`), ou
  nom newserv composé.
  - `TObjWarpBossMulti(off)/TObjWarpBoss(on)` donne `TObjWarpBoss_create` d'après le
    constructeur appelé.
  - `TOHangceilingCave01*` est le préfixe commun des trois classes construites
    (`…Key`, `…KeyQuick`, `…Normal`).

**Non nommés (3).** Pour `__ELEVATOR__` (`8C1C2DBC`), `__LENS_FLARE__` (`8C255390`) et
`__LENS_FLARE_SWITCH_COLLISION__` (`8C25540C`), newserv n'a qu'un nom de remplacement, et la
fabrique n'appelle que le constructeur d'une classe anonyme.

### 2.2 `data-ref` : tables qui associent un nom à du code

- **Table des zones `8C313A80`.** Elle contient 18 entrées de 12 octets
  `{char *NOM, code *init, code *release}`, de `CITY` à `VERSUS2`. Le jeu teste d'ailleurs
  `zone < 0x12` (`8C08D260`). La fonction de la colonne 1 charge la banque de sons de la zone
  (`se_city.mlt`, `se_forest2.mlt`, `se_boss04.mlt`…), initialise les systèmes et crée les
  contrôleurs. Celle de la colonne 2 les libère. On le vérifie entrée par entrée : chaque
  `init` appelle `8C033EF4`, `8C03C6F0`, `8C122EC8` et `8C122F68`, que toutes les `init`
  appellent et qu'aucune `release` n'appelle. Inversement, chaque `release` appelle `8C033F3C`,
  `8C03C710`, `8C100894` et `8C122F18`. Résultat : 36 noms, de `area_city_init` à
  `area_versus2_release`. Il faut y ajouter les trois fonctions qui indexent la table par le
  numéro de zone courant (`mov.l #8C313A80,Rn` suivi de `add #4` ou `add #8`) :
  `area_dispatch_init` (`8C0E7984`, qui écrit aussi la zone courante dans `8C45C904`) et
  `area_dispatch_release` (`8C0E792C` et `8C0E79E4`).
- **Tables de balises de texte `8C3245C8` et `8C3429C0`.** Ce sont des entrées
  `{char *balise, code *expansion}` : `"hero name"`, `"pl_job"`, `"last_chat"`,
  `"quest title"`, etc. Chaque fonction ajoute un texte au tampon de sortie : `strlen`
  (`8C12B4B0`), `strcpy` (`8C18EC88`), puis avance le curseur global commun à la table
  (`8C4EBFE4` ou `8C516724`). La confiance est `probable` quand la fonction charge ce curseur
  commun. On obtient 14 noms, de `text_tag_hero_name` à `text_tag_title_string`.

### 2.3 `ctor-caller` : fabriques

Une fonction est une fabrique de `X` (`X_create`) si elle remplit trois conditions :
- elle appelle un allocateur : `THeap_heap_alloc`, `THeap_operator_new`, `malloc9` ou
  `THeap_heap_zalloc` ;
- elle appelle le ou les constructeurs d'une seule classe nommée `X`, ou ceux de sous-classes
  dont tous les noms commencent par `X` (la sous-classe est alors choisie par un `switch`) ;
- elle fait au plus un autre appel et ne dépasse pas 200 octets.

Si la fabrique installe elle-même une autre vtable (constructeur dérivé inliné), `X` est la
classe de cette vtable. Par exemple, `8C1739D4` appelle `TObject_ctor` puis installe
`vtable_TQuestThread` : le nom proposé est `TQuestThread_create`, pas `TObject_create`. Cette
fonction fait 146 octets : l'entrée reste donc `speculative`.

- `probable` (327) pour une **fabrique pure** : aucun autre appel, et 120 octets au plus,
  literal pool compris.
- `speculative` (38, commentaire seulement) dans les autres cas. Voir le § 5 pour la raison.

Parmi les 327 fabriques pures, 204 sont des fonctions créées. La plupart sont atteintes
par des tableaux de pointeurs :
- 150 viennent de la table des fabriques d'armes `8C322AD4…8C322D2C`
  (`TItemWpnSaber_create`, `TItemWpnEggman_create`…, indexée par le type d'arme) ;
- 13 viennent de celle des objets consommables, `8C313A34…` (`TItemObjHpRecover_create`…) ;
- 6 viennent de la table des comptoirs `8C3176C0` (§ 4).

Les collisions de noms reçoivent le suffixe `_<ADDR>`, par exemple
`TParticleCtrl_create_8C0A8024`. La classe a alors plusieurs fabriques aux paramètres
différents.

### 2.4 `string` : messages qui nomment leur fonction

Le script parcourt toutes les chaînes de l'image et retient celles qui nomment une fonction
(`message_idents`). Quatre formes sont reconnues, par ordre de priorité :
1. `… in mwSndOpenPort` ;
2. `…(ADXF_Tell)` ;
3. `E2003 mwSfdStop:…`, `cvFsOpen #4:…`, `LoadBinModel: %s load failed.`,
   `Command_Save : CANNOT GET BUFFER` ;
4. `E1212:mwlRnaStartTrans rna->sj=NULL`.

L'identifiant doit ressembler à un nom de fonction : en camelCase ou avec un `_`, sans être un
nom de classe ni du tout-majuscule (`CR_RT:` est exclu).

Une chaîne de la forme `E1227:sdX return error`, sans `in Y`, nomme l'appel qui a échoué, pas
l'appelant. Elle est ignorée.

**Confiance.**
- `probable` (78) si tous les messages nommants de la fonction donnent le même identifiant,
  et si aucune autre fonction ne le revendique avec autant de messages.
- `speculative` (10) sinon : `ADXF_Open` est revendiqué par 4 fonctions, `gdCiOpen` par 3,
  `LoadPvmFileTls`/`psoLoadTexturePvmFile`, `mwPlyCreate`/`mwPlyCreateSofdec`.

**Préfixe de classe.** Dans le code du jeu, une fonction qui charge aussi la chaîne d'un nom
de classe reçoit le préfixe de cette classe. Exemple : `TGroupSetEditor_Command_Save` et
`TGroupEnemySetEditor_Command_Save`, deux fonctions distinctes au même message.

**Répartition.** Presque tous ces noms viennent des bibliothèques CRI (ADX, Sofdec, MWSFD,
cvFs) liées dans le SDK. 32 de ces fonctions n'existaient pas dans Ghidra : `cvFsChangeDir`,
`cvFsMakeDir`, `ADXF_ReadSj32`, `mwSndPlay`… Côté jeu, on trouve `LoadBinModel`,
`LoadBinMotion`, `LoadTextureSub` et les commandes des éditeurs de placement.

### 2.5 `callgraph` : enveloppes

Une enveloppe triviale ne contient que des déplacements de registres, des constantes, des
chargements de littéraux, la sauvegarde de `pr` ou de `r8–r14`, un seul `jsr`, `jmp`, `bsr` ou
`bra`, puis `rts`. Elle fait 48 octets au plus. Elle prend le nom de sa cible suivi de
`_wrap`. Pour une cible issue d'une signature SDK, on garde la partie symbole :
`r11.libsofdec.a._ADXSTM_Close` donne `ADXSTM_Close_wrap`.

La confiance est celle de la cible : `certain` pour une signature SDK `USER_DEFINED`, sinon
celle du nom de la cible. Le calcul est itéré jusqu'à un point fixe : une enveloppe d'une
fabrique devient `TCameraBehaiv_create_wrap`.

Une constante passée en plus reste une enveloppe : `UTY_MemsetDword_wrap` remplit 13 mots
avec −1. Le nom dit donc « appelle X », pas « est X ».

## 3. Application à Ghidra (T004)

`ApplyMethodNames.java` ne convenait pas tel quel : le CSV a 6 colonnes au lieu de 7. On a
écrit `tools/ghidra/ApplyFunctionNames.java`, sur le même modèle.

1. Un nom `USER_DEFINED` ou `IMPORTED` n'est jamais remplacé.
2. Un nom `DEFAULT` est remplacé si la confiance est `probable` ou `certain`. Un nom
   `ANALYSIS` n'est remplacé qu'à la même condition, et l'ancien nom est alors noté dans le
   commentaire. Une entrée `speculative` ne donne qu'un commentaire, et ne crée jamais de
   fonction.
3. Le commentaire de plateau reçoit `[provenance/confiance] note (source)`. L'ajout est
   idempotent.
4. Le script affiche un résumé `ApplyFunctionNames: N appliqués, M ignorés (raisons)…`.

Une fonction absente est créée par désassemblage puis `createFunction`, sauf si l'adresse est
dans le corps d'une autre fonction. Quatre fabriques d'armes (`8C24B480`, `8C24B698`,
`8C25BF84`, `8C25D808`) commençaient dans un `undefined8` posé par l'auto-analyse, sans doute
l'alignement d'un littéral voisin. Le script efface ce type de donnée, seulement s'il
s'appelle `undefined…`, avant de désassembler.

Journal de la mesure sur `build/ghidra-p3-1` :

```
ApplyFunctionNames: 773 appliqués, 48 ignorés (48 confiance speculative (commentaire seul));
  0 déjà nommés, 542 fonctions créées (4 donnees undefined effacees), 0 noms ANALYSIS remplacés,
  821 commentaires ajoutés
(seconde passe) ApplyFunctionNames: 0 appliqués, 48 ignorés (...); 773 déjà nommés,
  0 fonctions créées (0 donnees undefined effacees), 0 noms ANALYSIS remplacés, 0 commentaires ajoutés
```

Exemple de C après application. La fonction n'existait pas avant :

```c
/* [ctor-caller/probable] alloue puis appelle 8C24B4CC (ctor de TItemWpnShuriken); pointeur en
   8C322BCC (ctor:8C24B4CC) */
int TItemWpnShuriken_create(int param_1)
{
  ...
    iVar1 = THeap_heap_alloc(DAT_8c4ea2e0,0x234);
    if (iVar1 != 0) {
      TItemWpnShuriken_ctor(iVar1,DAT_8c4794e0,param_1);
  ...
```

## 4. Tables trouvées

**Tables de création par zone.** Les tableaux `8C2F7920` (objets) et `8C2FA308` (ennemis)
sont indexés par le numéro de zone, le même que celui de la table des zones :

| Zone | Nom (`8C313A80`) | Table d'objets | Table d'ennemis |
|---|---|---|---|
| 0 | CITY | `8C2F4530` | `8C2F9A18` (PNJ 0x01–0x32) |
| 1 | FOREST01 | `8C2F47F0` | `8C2F9C68` |
| 2 | FOREST02 | `8C2F4BB0` | `8C2F9CC8` |
| 3 | CAVE1 | `8C2F4F80` | `8C2F9D58` |
| 4 | CAVE2 | `8C2F5310` | `8C2F9DB8` |
| 5 | CAVE3 | `8C2F5780` | `8C2F9E18` |
| 6 | MACHINE1 | `8C2F5B90` | `8C2F9E88` |
| 7 | MACHINE2 | `8C2F5F40` | `8C2F9E88` |
| 8 | ANCIENT1 | `8C2F6310` | `8C2F9EF8` |
| 9 | ANCIENT2 | `8C2F6740` | `8C2F9F68` |
| 10 | ANCIENT3 | `8C2F6B60` | `8C2F9FF8` |
| 11 | BOSS01 | `8C2F6F90` | `8C2FA098` (0xC0 `TBoss1Dragon`) |
| 12 | BOSS02 | `8C2F6F90` | `8C2FA0B8` (0xC1 `TBoss2DeRolLe`) |
| 13 | BOSS03 | `8C2F7090` | `8C2FA0D8` (0xC2–0xC7 Vol Opt) |
| 14 | BOSS04 | `8C2F71C0` | `8C2FA148` (0xC8 `TBoss4DarkFalz`) |
| 15 | VISUAL LOBBY | `8C2F7320` | `8C2FA168` |
| 16 | VERSUS1 | `8C2F73A0` | `8C2FA228` |
| 17 | VERSUS2 | `8C2F7630` | `8C2FA298` |

La table d'ennemis `8C2FA188` (9 entrées) n'est pas référencée par ce tableau. Son usage reste
à trouver. La liste complète des fabriques et de leur justification s'obtient avec
`python3 tools/name_functions.py --tables`.

**Autres tables exploitées :**

| Table | Contenu | Noms |
|---|---|---|
| `8C322AD4`…`8C322D2C` | tableau de fabriques d'armes, indexé par le type d'arme | 150 `TItemWpn…_create` |
| `8C313A34`… | fabriques des objets consommables | 13 `TItemObj…_create` |
| `8C313A80` | zones `{nom, init, release}` | 36 + 3 répartiteurs |
| `8C3245C8`, `8C3429C0` | balises de texte `{balise, expansion}` | 14 |

**Table repérée mais non exploitée.** Les comptoirs (`8C3176C0`) sont des entrées
`{nom, f1, f2, création de séquence, f4}` : `"WEAPON STORE"`, `"MEDICAL CENTER"`… La colonne 3
est nommée par la règle `ctor-caller` (`TMedicalCenterSequence_create`). Les colonnes 1, 2 et
4 sont des accesseurs de 6 à 8 octets sur la globale `8C4E8640`, dont le rôle n'est pas établi.

## 5. Impasses et limites

- **Peu de chaînes nommantes dans le code du jeu.** Le C++ de Sonic Team journalise peu. Les
  messages de TProtocol étaient déjà exploités en phase 2. Seuls 78 noms sûrs viennent des
  chaînes, en majorité dans le middleware CRI. Les fonctions qui ne référencent qu'un nom de
  fichier (`bm_ene_bm5_wolf_a.bml`, `clear.adx`) ne sont pas nommées : le fichier ne dit pas
  si la fonction le charge, le joue ou le libère.
- **Faux positif de la première version de `ctor-caller`.** La règle « alloue et construit
  une seule classe » nommait `TDuelEffectString_create` la fonction `8C259E80`. C'est en
  réalité une étape de la machine à états de `TDuelEffectCtrl` : elle teste un compteur, crée
  le texte « end » et joue `end.adx`. Elle nommait aussi des bascules ouvrir/fermer, comme
  `8C0DD74C` (`TWindowGetComCard`), et des mises à jour de singleton (`8C2693F0`). D'où la
  règle de la **fabrique pure** : 38 entrées sont passées en `speculative`.
  `TObjPlayer_create` (`8C01E790`) en fait partie : elle appelle aussi une vérification.
- **Fabrique appelant le constructeur de la classe de base.** Sans contrôle de la vtable
  installée, `8C0A4D2C` aurait été nommée `TObject_create`. La règle du § 2.3 corrige ce cas
  et nomme la classe dérivée, ou rejette l'entrée si cette classe est anonyme.
- **Noms revendiqués par plusieurs fonctions.** `ADXF_Open` (4 fonctions), `gdCiOpen` (3) et
  `LoadPvmFileTls` (2) partagent un message, sans doute à cause de code inliné ou de variantes.
  Ils restent `speculative`.
- **Débuts de fonctions.** La remontée vers le prologue peut se tromper si un `bra` est suivi
  d'un `mov.l Rm,@-r15` au milieu d'une fonction. Deux garde-fous limitent le risque : le code
  atteignable doit couvrir le chargement, et Java refuse toute adresse incluse dans le corps
  d'une fonction existante. Aucun cas n'a été vu dans les échantillons.
- **Fonction de journal des chargeurs.** `FUN_8c03f2c4` reçoit les messages
  `LoadBinModel: %s…`. C'est probablement un `printf` de debug, mais aucune règle générique ne
  le prouve. Il n'est pas nommé.
- **Effet sur d'autres fichiers.** Les 542 nouveaux débuts changent les notes de
  `class-hierarchy.csv` à la reconstruction suivante. Onze lignes `ctor inline dans X`
  désignent désormais le vrai début de la fabrique (`8C0FF1F8` au lieu de `8C0FF1A0`, par
  exemple). Les colonnes vtable, classe, ctor et dtor ne changent pas. `method-names.csv` est
  identique (vérifié en relançant `pso_gc_match.py` sur le `functions.csv` d'après).

## 6. Échantillon relu (`--sample 20 --seed 2026`)

Commande : `python3 tools/name_functions.py --sample 20 --seed 2026`, tirage parmi les 773 noms
applicables. Chaque fonction a été relue : C exporté (`build/decomp/`) pour les fonctions qui
existaient déjà, désassemblage `sh-elf-objdump` annoté pour les fonctions créées.

| Adresse | Nom | Source | Verdict |
|---|---|---|---|
| `8C0134F0` | `TFog_create` | ctor-caller | ✔ `THeap_heap_alloc(0x20)` puis `TFog_ctor(obj, g_parent, p1)`, rien d'autre |
| `8C0A1768` | `TCameraBehaiv_create` | ctor-caller | ✔ alloue `0xA4`, appelle `TCameraBehaiv_ctor`, renvoie l'objet |
| `8C0A8024` | `TParticleCtrl_create_8C0A8024` | ctor-caller | ✔ vérifie l'indice d'effet (`< 8C30F660`), alloue `0x68`, appelle `TParticleCtrl_ctor` ; une des 15 fabriques `probable` de la classe |
| `8C11ADA0` | `TObjEnePanarms_create` | create-table | ✔ ennemi 0x65 : alloue un `TObjControl` puis l'objet, appelle `TObjEnePanarms_ctor` |
| `8C123168` | `area_boss02_init` | data-ref | ✔ charge `se_boss02.mlt`, appelle les quatre initialisations communes, puis des fonctions propres à De Rol Le |
| `8C179AF8` | `TItemWpnCBringer_create` | ctor-caller | ✔ fonction créée : si l'argument est non nul, alloue `0x234` et appelle `TItemWpnCBringer_ctor` ; pointée par la table d'armes |
| `8C1CEB9C` | `TORockCaveL01_create` | create-table | ✔ objet 0xD3 : ctor parent, puis noms `TORockCave` puis `TORockCaveL01` écrits (constructeurs inlinés) |
| `8C1D918C` | `TObjCity_Season_HalloweenPumpkin_create` | create-table | ✔ objet 0x4F : nom `"TObjCity_Season_HalloweenPumpkin"` écrit dans `m_name` |
| `8C245018` | `TItemWpnBasyoSen_create` | ctor-caller | ✔ même gabarit que les autres fabriques d'armes, `TItemWpnBasyoSen_ctor` |
| `8C2464BC` | `TItemWpnChaoCane_create` | ctor-caller | ✔ idem, `TItemWpnChaoCane_ctor` |
| `8C247F8C` | `TItemShootFast_create` | ctor-caller | ✔ fonction créée : alloue `0x68`, passe 3 arguments et `fr4` au ctor, renvoie l'objet |
| `8C24BF7C` | `TItemWpnTwinGun_create` | ctor-caller | ✔ fabrique d'arme, `TItemWpnTwinGun_ctor` |
| `8C254360` | `TItemShootBasyoSen2_create` | ctor-caller | ✔ même gabarit que `TItemShootFast_create`, `TItemShootBasyoSen2_ctor` |
| `8C257718` | `TOVS2Wreck02_create` | create-table | ✔ objet 0x1A2 : `TOVS2_ctor` puis nom `"TOVS2Wreck02"` |
| `8C258F38` | `TItemObjSolAtomizer_create` | ctor-caller | ✔ fabrique d'objet consommable, `TItemObjSolAtomizer_ctor` |
| `8C25C70C` | `TItemWpnOnMachineGun_create` | ctor-caller | ✔ fabrique d'arme, `TItemWpnOnMachineGun_ctor` |
| `8C25F4D4` | `TItemWpnUnknownClaw_create` | ctor-caller | ✔ fabrique d'arme, `TItemWpnUnknownClaw_ctor` |
| `8C267940` | `TObjWarnChime_create` | ctor-caller | ✔ alloue `0x3C`, `TObjWarnChime_ctor(obj, p1)`, renvoie l'objet |
| `8C3656A2` | `cvFsGetMaxByteRate` | string | ✔ fonction créée : si le handle est nul, message `cvFsGetMaxByteRate #1:handle error` et retour 0 ; sinon appel par la table du périphérique |
| `8C3E7C8E` | `Comm_Int_wrap` | callgraph | ✔ `mov.l #Comm_Int,r3 ; jmp @r3` |

**Verdict : 20/20 cohérents.** L'échantillon global reflète la composition du fichier : les
fabriques y dominent. L'échantillon par source (`--per-source`, 8 noms par provenance, § 2)
couvre aussi les chaînes, les zones et les enveloppes : 40/40 cohérents.

## 7. Nuance sur SC-002

SC-002 demande au moins 500 fonctions passées « d'anonymes à nommées » avec un nom
sémantique. Le compteur de `tools/coverage.py` progresse de **+773**.
- **231** sont des `FUN_` renommées.
- **542** sont des fonctions que Ghidra ne connaissait pas. C'était du code anonyme, mais ce
  n'étaient pas des « fonctions » au sens de `functions.csv`.

Si l'on ne compte que les `FUN_`, le seuil de 500 n'est pas atteint. On le signale pour que
l'agent principal tranche. Le gain en part de fonctions nommées (+3,2 points) tient compte du
dénominateur augmenté de 542.

## 8. Reproduction

```sh
# 1. Noms (lit symbols/functions.csv, class-hierarchy.csv, method-names.csv, newserv)
python3 tools/name_functions.py --stats                    # écrit symbols/function-names.csv
python3 tools/name_functions.py --tables                   # tables de création, fabriques
python3 tools/name_functions.py --sample 20 --seed 2026    # échantillon publié (§ 6)
python3 tools/name_functions.py --sample 8 --seed 2026 --per-source

# 2. Application et mesure sur une copie Ghidra (jamais build/ghidra)
S=$(mktemp -d)
/opt/ghidra/support/analyzeHeadless build/ghidra-p3-1 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ExportFunctions.java $S/before.csv \
  -postScript ApplyFunctionNames.java "$PWD/symbols/function-names.csv" \
  -postScript ExportFunctions.java $S/after.csv
# couverture : copier tools/coverage.py et symbols/{class-hierarchy,signatures,vtables}.csv dans
# un répertoire temporaire, y placer after.csv en symbols/functions.csv, puis
# python3 <tmp>/tools/coverage.py p3-1-after --no-append

# 3. Point fixe : même fichier en partant de l'export d'après application
python3 tools/name_functions.py --functions $S/after.csv --out $S/fn2.csv --quiet
cmp symbols/function-names.csv $S/fn2.csv
```

**Intégration dans `tools/rebuild.sh`** (à faire par l'agent principal) :
- lancer `python3 tools/name_functions.py` après `tools/pso_gc_match.py` ;
- ajouter `-postScript ApplyFunctionNames.java "$ROOT/symbols/function-names.csv"` après
  `ApplyMethodNames.java` et avant `ApplyTypes.java` et `ExportFunctions.java`.

La première reconstruction après intégration met à jour les notes de `class-hierarchy.csv`
(§ 5). Il faut la committer avant la double reconstruction de SC-007.
