# 06 — Noms sémantiques des méthodes (pso-gc → DC)

_Chantier US2 (tâches T012 à T016), 2026-10-16._

Le but est de remplacer des noms structurels (`vt8C26C464_v05`, `TObjPlayer_v04`) par des noms
qui disent ce que fait la méthode (`TTcpSocket_open`, `TObjPlayer_log`), en s'appuyant sur la
décompilation *matching* partielle de PSO GameCube (`../misc/pso-gc`). Le code C++ de SEGA est le
même ; seul le processeur change (PowerPC contre SH-4).

## Résumé

- **6 classes ancrées** sur leur vtable DC, retrouvées dans l'image elle-même puis recoupées avec
  les dumps : `TObject` 8C26CAA4, `TMainTask` 8C26CA88, `TSocket` 8C26C494, `TTcpSocket` 8C26C464,
  `TUdpSocket` 8C26C434 (classe sœur, absente de pso-gc) et `TProtocol` 8C26C9A0. `THeap` (sans
  vtable) et le chiffrement (`PSOV3EncryptionTCP` sur GC, algorithme v2 sur DC) sont retrouvés par
  leurs appels et leurs constantes.
- **114 méthodes pso-gc** reliées à du code DC ; **55 non retrouvées**, chacune avec sa raison
  (dont 13 méthodes inline et 8 virtuelles pures, qui n'ont pas de corps séparé).
- `symbols/method-names.csv` : **2 545 entrées** (488 `certain`, 2 056 `probable`,
  1 `speculative`). Elles comprennent 64 règles, 82 méthodes de `TProtocol` nommées par leur
  propre message de journal SEGA, 4 handlers nommés par la table de dispatch, et 2 395 méthodes
  virtuelles propagées aux 1 115 vtables de la famille `TObject`.
- **Gain mesuré** sur la copie `build/ghidra-us2` : +1 552 noms sémantiques (2 225 → 3 777) et
  −1 484 noms structurels (3 779 → 2 295), au sens de `tools/coverage.py`. Ce gain dépend des noms
  de classes de `symbols/class-hierarchy.csv` (chantier US1). Sans ce fichier, le gain strict
  tombe à 106, mais 2 018 méthodes reçoivent quand même un nom de méthode sémantique dans une
  classe anonyme (`vt8C26C3F0_dtor`). Voir [Résultats](#résultats-chiffrés).

## Découvertes sur le framework DC

Ces observations, vérifiées sur le code, corrigent ou complètent [03-classes-rtti](03-classes-rtti.md).

1. **TObject a 5 virtuelles sur DC, contre 4 sur GC.** Le slot 4 est `log(const char *)` :
   virtuel sur DC, non virtuel sur GC. Partout où pso-gc appelle `log(get_sock_status_name(...))`
   (`TTcpSocket::open`, `send`…), le code DC fait un appel virtuel à `+0x18`, avec la même chaîne
   d'état (`SUCCESS`, `API_NOBUF`…). `TObject::log` (8C033470) saute vers une fonction vide
   (8C011EFC), l'équivalent du `debug_print` vide de GC. Les slots 0 à 3 gardent l'ordre de GC :
   dtor, run_task, render, render_shadows.
2. **Doute sur le slot 3 (`render_shadows`).** Dans `TObject`, le slot 3 est vide comme dans GC,
   et un parcours récursif (8C0332D8) l'appelle sur tous les nœuds, comme
   `render_shadows_for_each_node`. Mais sur DC, `TMainTask` le redéfinit pour afficher des
   statistiques de debug (« Heap free size », « Exec Time »), et `TProtocol::run_task` l'appelle à
   la place du `some_stub()` non virtuel de GC. Le nom est conservé par position, avec une
   confiance plafonnée à `probable`.
3. **Les virtuelles pures valent 0.** La vtable de `TSocket` a 5 slots TObject suivis de 5 mots
   nuls : `open`, `close`, `recv`, `send(u8*)` et `send(u8*, size)`, toutes pures. C'est pour
   cela que `find_vtables.py` ne lui compte que 5 méthodes. Ces zéros servent d'indice pour
   reconnaître `TSocket`.
4. **Le nom de classe est stocké par le constructeur, juste après l'installation de la vtable.**
   Par exemple, `TProtocol_ctor` installe `vtable_TTcpSocket`, stocke `TTcpSocket_name` (constructeur
   inline de TTcpSocket), puis fait de même avec `vtable_TProtocol` et `TProtocol_name`. La chaîne
   n'est pas chargée directement : le code passe par une variable de `.data` (`const char *X_name`).
5. **TProtocol écrit son propre nom de méthode dans le journal.** Chaque méthode appelle `log()`
   avec un nom SEGA : `SndLogin2`, `RcvError`, `SeqJump`… Ce nom correspond à pso-gc en remplaçant
   `Snd`/`Rcv` par `send_`/`recv_` et en passant en snake_case : `SndUpdateCharaDataV2` →
   `send_update_chara_data_v2`, `RcvDownLoadHead` → `recv_download_head`, `RcvBaner` →
   `recv_banner`. C'est une seconde source, indépendante de la table de commandes. Elle nomme
   aussi 26 méthodes propres à DC (`SndPsoRegist`, `RcvPsoConnectV2`, `GetServerTime`…).
6. **La table de dispatch de `TProtocol::handle_command`** est construite au premier appel. Le
   code recopie un tableau statique de pointeurs de méthodes (8C2F307C, entrées de 12 octets
   `{delta, index, pfn}` au format GCC 2.x) à côté d'un tableau de numéros de commande (8C2F3358,
   pas de 16). Ses 61 entrées suivent **le même ordre** que la table de pso-gc. Les commandes 0x17,
   0x88 et 0x8A, que GC a commentées, sont présentes sur DC.
7. **`TMainTask::TMainTask` contient `init_main_task`.** Le constructeur crée `obj_heap`
   (`new THeap(0x60000, 16)`, en 8C4EA2E0) puis `alt_heap` (`0x10000`, en 8C4EA2E4), et enfin
   les objets `TL_xx` (10 pointeurs à partir de 8C45C980). Ghidra n'avait pas créé de fonction à
   cette adresse (8C033498).
8. **Le chiffrement DC n'a pas de vtable.** Les rôles de `PSOV3EncryptionTCP` (ctor, init,
   update_stream, next, encrypt) se retrouvent un à un en 8C0380A0 à 8C0381FC. L'algorithme est
   celui de PSO v2 (table de 56 mots, indice `21·i mod 55`, nommé `PSOV2Encryption` par newserv).
   Le chiffrement GC v3 n'a pas d'équivalent sur DC.
9. **THeap est quasi identique à GC** : `heap_alloc` arrondit avec `(size + align + 7) & -align`
   (`sizeof(heap_node) - 1 = 7`) et `heap_free` fusionne avec les blocs voisins. `operator delete`
   est inline, `operator new` est un appel à `malloc` de 6 octets.

## Méthode (`tools/pso_gc_match.py`)

L'outil est déterministe et lit seulement les fichiers versionnés, la baserom et `../misc/pso-gc`.
Les indices viennent du binaire, décodé par `tools/sh4feat.py`, un mini-décodeur SH-4 sans Ghidra.
Pour chaque fonction, il extrait :

- les appelés : littéraux `mov.l @(disp,PC)` qui pointent vers un début de fonction, plus `bsr`
  et `bra` ;
- les constantes (`mov #imm`, `mov.w`, littéraux, `tst/and/or/xor/cmp #imm`) ;
- les déplacements de champ (`@(disp,Rn)`, `@(R0,Rn)` avec R0 connu, et `add #imm,Rn` suivi
  d'un accès `@Rn`) ;
- les appels virtuels (lecture de `+0x18`, puis lecture du slot) ;
- les chaînes, y compris l'adressage GCC `base + offset` des chaînes.

Il procède en quatre couches. La colonne `note` du CSV indique, pour chaque entrée, la couche
et les indices vérifiés.

1. **Ancres de classes.**
   - `TObject` est la vtable observée sous le plus de noms dans les dumps (37).
   - `TMainTask`, `TProtocol`, `TTcpSocket` et `TUdpSocket` sont retrouvées par la règle du point 4
     des découvertes : chaîne `"X"`, puis pointeur de `.data`, puis code qui le charge, puis
     vtable chargée juste avant dans la même fonction. Le résultat est recoupé avec `classes.csv`
     (accord pour TMainTask et TProtocol).
   - `TSocket` est la vtable que réinstalle le destructeur de `TTcpSocket`, et elle se termine par
     les 5 slots nuls.
2. **Règles.** Il y a une règle par méthode pso-gc retrouvée. Elle localise la fonction DC (slot
   d'une ancre, ou adresse trouvée pendant l'analyse ci-dessous) et liste des indices que l'outil
   **revérifie sur le binaire** à chaque exécution : slot, appelants et appelés, constantes,
   champs, appels virtuels, chaînes. La confiance est :
   - `certain` si tous les indices tiennent et couvrent **au moins deux catégories
     indépendantes** parmi position, graphe d'appels, constantes, chaînes et table de dispatch ;
   - `probable` s'ils ne couvrent qu'une catégorie ;
   - `speculative` dès qu'un indice échoue.

   Certaines règles plafonnent la confiance quand la correspondance a une limite connue
   (slot 3, surcharges, classes sans équivalent GC).
3. **Journal SEGA et table de dispatch.**
   - Toute fonction qui fait `log()` avec un unique message `Snd*/Rcv*/Get*/Put*/Seq*` devient une
     méthode de `TProtocol`. Le motif est cherché dans tout le code : il n'existe qu'à cet endroit,
     hormis `GetFrameBuffer`, que l'outil écarte faute d'appel à `log`.
   - Indices pour `Rcv*` : la fonction est le handler, dans la table de dispatch DC, d'une
     commande que pso-gc associe au même `recv_*`.
   - Indices pour `Snd*` : appel virtuel `send` (slot 9) ou `open` (slot 5).
   - Les handlers sans message (0x60/0x62, 0xA2, 0xA3, 0xA5) sont nommés par la seule table
     (`probable`).
4. **Propagation (T014).** Les vtables qui partagent une fonction au même slot sont regroupées
   (union-find) : 1 115 vtables forment la famille de `TObject`. Chaque fonction trouvée aux slots
   0 à 4 de cette famille reçoit `dtor`, `run_task`, `render`, `render_shadows` ou `log`, et aux
   slots 5 à 9 des vtables `TSocket`, `open`, `close`, `recv`, `send_cstr` ou `send`. Le nom est
   `<ClasseDéfinissante>_<méthode>`. La classe définissante est la plus haute des vtables qui
   contiennent la fonction à ce slot : on remonte `parent_vtable` de `class-hierarchy.csv`, ou à
   défaut on prend la vtable la plus courte, ancres en premier. Une méthode héritée sans
   redéfinition garde ainsi le nom de la classe qui la définit. Pour le nom de classe :
   - les noms des dumps et des ancres sont `certain` ;
   - les noms de `class-hierarchy.csv` ne sont retenus qu'à partir de `probable`, et ils
     plafonnent la confiance de l'entrée à la leur ;
   - une classe sans nom donne `vt<ADDR>`.

   Les destructeurs passent `certain` quand ils installent leur propre vtable puis appellent
   `heap_free` ou un destructeur parent. Les autres slots restent `probable`, avec la position
   pour seul indice.

Les doublons de noms (deux vtables avec la même étiquette de classe) reçoivent un suffixe
`_<ADDR>`. La fonction qui porte déjà ce nom le garde.

### Application dans Ghidra (`tools/ghidra/ApplyMethodNames.java`)

Le postScript prend en argument le chemin du CSV et applique les règles 1 à 4 du contrat :

- il ne touche jamais un nom `USER_DEFINED` ni `IMPORTED` ;
- il remplace un nom `DEFAULT` ou `ANALYSIS` seulement à partir de `probable`, et consigne
  l'ancien nom dans le commentaire de plateau ;
- il ajoute la ligne `[provenance/confidence] note`, y compris pour les entrées ignorées, avec le
  nom proposé, pour garder la preuve visible ;
- il affiche un résumé final.

Il crée la fonction si l'adresse n'en porte pas, et la saute si elle se trouve dans le corps
d'une autre. Les noms sont posés en `ANALYSIS` : une session de RE manuelle les écrase donc
toujours. Le script est idempotent.

## Résultats chiffrés

Tous les chiffres viennent des commandes de la section [Reproduction](#reproduction). Entrées :
`symbols/vtables.csv` (sha1 `85adc7e9…`), `symbols/functions.csv` (`a78cd947…`) et
`symbols/class-hierarchy.csv` du chantier US1, état de travail du 2026-10-16 (`2accd04a…`).

**`symbols/method-names.csv`** (`python3 tools/pso_gc_match.py`) :

| | avec `class-hierarchy.csv` | sans (`--no-hierarchy`) |
|---|---|---|
| Entrées | 2 545 | 2 545 |
| `certain` / `probable` / `speculative` | 488 / 2 056 / 1 | 1 196 / 1 348 / 1 |
| Provenance `pso-gc` / `heuristic:pso_gc_match` | 2 517 / 28 | 2 517 / 28 |
| Couches règle / journal / table / propagation | 64 / 82 / 4 / 2 395 | 64 / 82 / 4 / 2 395 |
| Structurel → sémantique | 1 485 | 40 |
| `FUN_` → sémantique | 66 | 66 |
| Structurel → méthode sémantique de classe anonyme (`vtXXXX_run_task`) | 573 | 2 018 |
| Déjà ce nom | 346 | 348 |
| Nom `USER_DEFINED` conservé (commentaire seul) | 60 | 60 |
| Fonction à créer | 11 | 11 |
| Renommage sémantique → sémantique | 3 | 1 |
| **Gain de noms sémantiques (critère `coverage.py`)** | **1 551** | **106** |

Sans la hiérarchie, la confiance `certain` est plus fréquente : les noms de classe viennent alors
des seuls dumps (`certain`), alors que ceux de US1 sont surtout `probable`. Les trois renommages
« sémantique → sémantique » corrigent une attribution de phase 1 :

- `TAdDrawLineCtrl_dtor` devient `TObject_dtor` ;
- `TMotorcycle_run_task` devient `TObjMesBase_run_task`, la classe parente qui définit la méthode ;
- `TObjEneShark_run_task` devient `vt8C272D20_run_task`. Ce nom est plus juste, mais il est
  anonyme, car la classe définissante n'a pas encore de nom.

**Test d'`ApplyMethodNames` sur `build/ghidra-us2`** (log `build/logs/us2-apply-method-names.log`) :

```
ApplyMethodNames: 2129 appliqués, 70 ignorés (1 confiance speculative (commentaire seul),
  9 creation de fonction impossible, 60 nom USER_DEFINED conserve); 346 déjà nommés,
  2 fonctions créées, 2536 commentaires ajoutés
```

Une deuxième exécution donne `0 appliqués … 2475 déjà nommés, 0 fonctions créées, 0 commentaires
ajoutés` : le script est idempotent. Sur l'export des fonctions de la copie après application
(`build/logs/us2-functions-after.csv`), avec le même critère que `coverage.py` :

| | avant | après |
|---|---|---|
| Fonctions | 16 196 | 16 198 |
| Nommées | 6 004 | 6 072 |
| Sémantiques | 2 225 | 3 777 |
| Structurelles | 3 779 | 2 295 |

SC-004 demande au moins 300 méthodes qui passent d'un nom structurel à un nom sémantique. Il est
atteint avec la hiérarchie d'US1 (1 485, plus 66 `FUN_`). Sans elle, il ne l'est pas au sens
strict (40 + 66).

## Échantillon vérifié (`--sample 20 --seed 2026`)

Tirage parmi les 2 544 noms applicables. Chaque nom a été vérifié à la main sur le code DC : le
slot dans la vtable, et le corps (appelés, champs) comparé au rôle attendu.

| Adresse | Nom | Conf. | Vérification sur le code DC |
|---|---|---|---|
| 8C0107B4 | TSocket_is_empty | certain | `return m_size(+0x2c) == 0` ; appelée en boucle par `parse_packet` comme `while (!is_empty())` |
| 8C078DB8 | TBoss1DragonEffBreath_dtor | probable | réinstalle 8C26F324, appelle le dtor parent puis `heap_free(obj_heap)` si `flag > 0` |
| 8C08656C | TButterfly_run_task | probable | slot 1 de 8C2703F8 ; mise à jour de position (`njAddVector`, `njRotateY`), sans dessin |
| 8C08AB74 | TeneFakeTecThunderEff_render | probable | slot 2 ; `njCalcPoint` et appels de dessin |
| 8C09A4F0 | vt8C270C54_run_task | probable | slot 1 ; logique de mise à jour (classe anonyme) |
| 8C0FFDD8 | TOAirconCave01_render | probable | slot 2 ; push/pop de matrice (8C38F718/8C38F980) et `njRotateY` |
| 8C1124A0 | TObjGyaranzoMissile_run_task | probable | slot 1 ; mise à jour (collisions, déplacement) |
| 8C144478 | TBoss2DeRolLe_dtor | probable | réinstalle sa vtable puis dtor parent et `heap_free` |
| 8C1747B8 | TObjItemNameSelect_dtor | probable | idem |
| 8C1C427C | TODragonflyMachine01_dtor | probable | idem |
| 8C1D0714 | vt8C2822F4_render | probable | slot 2 ; appels de dessin (classe anonyme) |
| 8C21C6D0 | TObjDFYutai_dtor | probable | réinstalle sa vtable puis dtor parent et `heap_free` |
| 8C223F70 | vt8C283E88_dtor | certain | réinstalle 8C283E88, appelle `TObject_dtor` puis `heap_free` |
| 8C228CDC | TObjDFDemo1_dtor | probable | idem (nom de classe US1 `probable`) |
| 8C24A424 | TItemWpnRikoBlade_dtor | probable | idem |
| 8C250EE8 | TObjNpcRico_render | probable | slot 2 ; push/pop de matrice et `njRotateY` |
| 8C2586EC | TItemObjTrapVision_dtor | certain | réinstalle sa vtable, dtor parent, `heap_free` |
| 8C25E268 | TItemWpnOnTwinGun_dtor | probable | idem |
| 8C26284C | TObjHexLine_render | probable | slot 2 ; appelle une routine de tracé |
| 8C269A04 | TAdPSOConv_render | probable | slot 2 ; redéfinition vide (`rts`), distincte de `TObject_render` |

Résultat : 20 sur 20 sont cohérents avec le rôle du slot. Pour les entrées `probable` de la
propagation, la partie *classe* du nom repose sur US1 : elle n'est pas vérifiable par ce chantier.

## Impasses et limites

- **Taille des fonctions Ghidra.** La taille exportée par `functions.csv` ne compte que le corps
  et exclut les literal pools. `handle_command` déborde ainsi de près de 0x200 octets au-delà de
  `start + size`, et son appel à `log` était invisible. `sh4feat.py` lit donc jusqu'au début de
  la fonction suivante, dans la limite de `2·size + 0x100`.
- **Chaînes en `base + offset`.** GCC charge un pointeur de base du pool de chaînes (8C2F3738)
  puis ajoute un décalage. Une recherche naïve des littéraux ne voyait aucun message `Snd*`. Le
  décodeur suit donc les registres de façon linéaire.
- **Champs.** Les champs au-delà de +0x1E (mot) ou +0x0F (octet) passent par `@(R0,Rn)` ou par
  `add #imm,Rn` : sans ces deux formes, `is_empty`, `next` et `set_port` restaient spéculatifs.
- **Table de dispatch vide dans l'image.** La table est remplie à l'exécution et la baserom
  contient des zéros. On lit donc le tableau statique source des pointeurs de méthodes (8C2F307C),
  et non la table en RAM. Les adresses des handlers ne figurent pas non plus comme littéraux
  dans le code.
- **Noms `USER_DEFINED` intouchables.** 60 entrées restent telles quelles, conformément à la
  règle 1 : les 53 handlers `cmd_XX_handler` de newserv, 6 méthodes virtuelles déjà nommées à la
  main (`TObjPlayer_update`, `TLockOnCursor_*`, `RevivableEffect_*`) et
  `TProtocol_wait_send_drain`. Ce dernier est en
  réalité `TTcpSocket::test_connection` : même boucle de 1 800 essais (0x708) et même seuil
  `m_send_window > 4095`. Le nom pso-gc n'est écrit qu'en commentaire. Il faudra décider à
  l'intégration s'il faut remplacer ces noms manuels.
- **Fonctions non créées.** Neuf cibles de vtable (8C082A58, 8C0C4E88, 8C0E3670, 8C0F06D4,
  8C1863F8, 8C18FFE0, 8C1CA6B0, 8C226510, 8C23A244) commencent par un prologue valide, mais
  `createFunction` échoue (le même échec existait déjà dans `ApplyVtables`). Il faudra sans
  doute nettoyer le listing (`clearListing`) puis désassembler.
- **Découpage erroné.** Ghidra coupe `all_parents_unqueued_for_destruction` en 8C03347C (`bra`)
  et 8C033490 (milieu de la boucle). Le nom est posé sur la vraie entrée, 8C03347C, mais la
  pseudo-fonction 8C033490 demeure.
- **Surcharges.** Les deux `SndAction` sont départagées par le nombre de paramètres que Ghidra
  déduit (5 contre 4) : `send_action_flags` (8C02EB7C) est plafonnée à `probable`.
- **Méthodes vides.** `empty_func`, `empty_func2`, `some_empty_func` et les autres fonctions
  vides n'ont pas d'appelant caractéristique : il est impossible de choisir parmi les dizaines
  de `rts; nop` de l'image.
- **Moteur de rendu GC.** Les passes de `TMainTask` (`render_geometry`, `render_effects`…)
  n'existent pas sur DC, où `TMainTask::render` appelle directement `render_nodes`.
- **Pas de dump Ghidra du client BB** en local (`newserv/notes/psobb/` ne contient que des
  ressources). Il aurait permis de nommer les slots au-delà de 4, propres au jeu (`TObjEnemy`…).

## Reproduction

```sh
# CSV + statistiques (lit symbols/class-hierarchy.csv s'il existe)
python3 tools/pso_gc_match.py
python3 tools/pso_gc_match.py --no-hierarchy --out /tmp/mn.csv   # phase-1 seule
python3 tools/pso_gc_match.py --quiet --report                    # tables de ce document
python3 tools/pso_gc_match.py --quiet --sample 20 --seed 2026     # échantillon

# Application sur une copie privée du projet Ghidra (jamais build/ghidra en parallèle)
/opt/ghidra/support/analyzeHeadless build/ghidra-us2 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$PWD/tools/ghidra" \
  -postScript ApplyMethodNames.java "$PWD/symbols/method-names.csv" \
  -postScript ExportFunctions.java "$PWD/build/logs/us2-functions-after.csv" \
  > build/logs/us2-apply-method-names.log 2>&1
grep ApplyMethodNames: build/logs/us2-apply-method-names.log
```

Dans le pipeline (`tools/rebuild.sh`, à intégrer par l'agent principal), l'étape se place après
`ApplyVtables.java` (qui pose les noms structurels) et après `ApplyHierarchy.java` (US1) :
`-postScript ApplyMethodNames.java "$ROOT/symbols/method-names.csv"`, puis on relance
`pso_gc_match.py` à chaque mise à jour de `class-hierarchy.csv` (T026).

## Pour aller plus loin

- **T026** : relancer l'outil quand US1 aura stabilisé `class-hierarchy.csv`. Chaque classe
  nommée transforme ses `vtXXXX_<méthode>` en noms sémantiques, et un nom `certain` de US1 fait
  remonter les destructeurs à `certain`.
- **Client BB** : un export Ghidra de `psobb.exe`, avec ses symboles RTTI/MSVC, nommerait les
  slots ≥ 5 des classes de jeu (`TObjEnemy`, `TItem`…). La propagation de la couche 4 s'y étend
  sans changement.
- **Autres classes de pso-gc à venir** : chaque nouvelle classe décompilée dans pso-gc se traite
  en ajoutant des règles à `pso_gc_match.py`. Les messages de journal SEGA (`log()` virtuel)
  existent peut-être dans d'autres sous-systèmes : il suffit d'élargir `LOG_RE`.
- **Fonctions non créées** : corriger le découpage autour de 8C033490 et créer les 9 fonctions
  qui manquent, puis relancer `ApplyMethodNames`.

## Annexe A — Table de référence pso-gc (T012, générée par `--report`)

Colonnes: `ordre` = rang parmi les virtuelles declarees dans la classe (en-tete pso-gc); `type` = V virtuelle, pure, inline.

| Classe | ordre | Methode pso-gc (nb param.) | type | Equivalent DC | Confiance |
|---|---|---|---|---|---|
| TObject |  | `allow_rendering_shadows`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `disallow_rendering_shadows`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `clear_flag_9`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `set_flag_9`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `get_flag_9`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `allow_rendering`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `disallow_rendering`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `clear_flag_3`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `set_flag_3`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `toggle_flag_3`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `queue_destruction`(0) | inline | non retrouvee (inline) | - |
| TObject |  | `TObject`(1) |  | `8C0330E4` TObject_ctor | certain |
| TObject | 0 | `~TObject`(0) | V | `8C03311C` TObject_dtor | certain |
| TObject |  | `operator_new`(1) |  | non retrouvee (merged) | - |
| TObject |  | `operator_delete`(1) |  | non retrouvee (merged) | - |
| TObject |  | `delete_children`(0) |  | `8C0331C0` TObject_delete_children | certain |
| TObject |  | `queue_destruction_for_each_node`(0) |  | non retrouvee (absent) | - |
| TObject |  | `run_tasks`(0) |  | `8C0331E4` TObject_run_tasks | certain |
| TObject |  | `render_nodes`(0) |  | `8C0332A4` TObject_render_nodes | certain |
| TObject |  | `render_shadows_for_each_node`(0) |  | `8C0332D8` TObject_render_shadows_for_each_node | probable |
| TObject |  | `render_nodes2`(0) |  | non retrouvee (absent) | - |
| TObject |  | `empty_func`(0) |  | non retrouvee (empty) | - |
| TObject |  | `set_parent`(1) |  | `8C0333FC` TObject_set_parent | certain |
| TObject | 1 | `run_task`(0) | V | `8C0111C4` TObject_run_task | probable |
| TObject | 2 | `render`(0) | V | `8C0111C8` TObject_render | probable |
| TObject | 3 | `render_shadows`(0) | V | `8C0111CC` TObject_render_shadows | probable |
| TObject |  | `empty_func2`(0) |  | non retrouvee (empty) | - |
| TObject |  | `log`(1) |  | `8C033470` TObject_log | probable |
| TObject |  | `get_node_count`(0) |  | non retrouvee (absent) | - |
| TObject |  | `all_parents_unqueued_for_destruction`(0) |  | `8C03347C` TObject_all_parents_unqueued_for_destruction | certain |
| TObject |  | `toggle_flag_9_if_flag_10_is_clear`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `TMainTask`(0) |  | `8C033498` TMainTask_ctor | certain |
| TMainTask |  | `render_screen_overlay`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `some_empty_func`(0) |  | non retrouvee (empty) | - |
| TMainTask |  | `tl_toggle_flag_3`(0) |  | `8C033A10` TMainTask_tl_toggle_flag_3 | probable |
| TMainTask |  | `tl_clear_flag_3`(0) |  | `8C033980` TMainTask_tl_clear_flag_3 | probable |
| TMainTask |  | `tl_delete_children`(0) |  | `8C033878` TMainTask_tl_delete_children | probable |
| TMainTask |  | `tl_02_toggle_flag_3`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `tl_02_clear_flag_3`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `empty_render_screen_overlay_func`(0) |  | non retrouvee (empty) | - |
| TMainTask |  | `run_tl_camera_tasks`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `unused_render_func`(0) |  | non retrouvee (empty) | - |
| TMainTask |  | `render_objects`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `render_ui`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `render_particle_effects`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `render_effects`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `render_geometry`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `func_80228bbc`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `func_80228c44`(1) |  | non retrouvee (absent) | - |
| TMainTask |  | `func_80228dbc`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `render_clipout_and_fade`(0) |  | non retrouvee (absent) | - |
| TMainTask |  | `init_main_task`(0) |  | non retrouvee (merged) | - |
| TMainTask | 0 | `~TMainTask`(0) | V | `8C0336C8` TMainTask_dtor | certain |
| TMainTask | 1 | `run_task`(0) | V | `8C03373C` TMainTask_run_task | probable |
| TMainTask | 2 | `render`(0) | V | `8C0337CC` TMainTask_render | probable |
| TMainTask | 3 | `render_shadows`(0) | V | `8C03385C` TMainTask_render_shadows | probable |
| THeap |  | `THeap`(2) |  | `8C122A50` THeap_ctor | certain |
| THeap |  | `~THeap`(0) |  | `8C122A98` THeap_dtor | probable |
| THeap |  | `operator_new`(1) |  | `8C122A44` THeap_operator_new | probable |
| THeap |  | `operator_delete`(1) |  | non retrouvee (merged) | - |
| THeap |  | `heap_alloc`(1) |  | `8C122AC8` THeap_heap_alloc | certain |
| THeap |  | `heap_zalloc`(1) |  | `8C122B0C` THeap_heap_zalloc | probable |
| THeap |  | `heap_free`(1) |  | `8C122B3C` THeap_heap_free | certain |
| TSocket |  | `TSocket`(1) |  | `8C010514` TSocket_ctor | certain |
| TSocket | 0 | `~TSocket`(0) | V | `8C0111D0` TSocket_dtor | certain |
| TSocket | 1 | `open`(0) | pure | non retrouvee (pure) | - |
| TSocket | 2 | `close`(0) | pure | non retrouvee (pure) | - |
| TSocket | 3 | `recv`(0) | pure | non retrouvee (pure) | - |
| TSocket | 4 | `send`(1) | pure | non retrouvee (pure) | - |
| TSocket | 5 | `send`(2) | pure | non retrouvee (pure) | - |
| TSocket |  | `resolve_domain`(1) |  | `8C0105B4` TSocket_resolve_domain | certain |
| TSocket |  | `set_ip_address`(1) |  | `8C0106F8` TSocket_set_ip_address | certain |
| TSocket |  | `set_port`(1) |  | `8C010728` TSocket_set_port | certain |
| TSocket |  | `next`(0) |  | `8C010778` TSocket_next | certain |
| TSocket |  | `is_empty`(0) |  | `8C0107B4` TSocket_is_empty | certain |
| TTcpSocket |  | `TTcpSocket`(1) |  | non retrouvee (merged) | - |
| TTcpSocket | 0 | `~TTcpSocket`(0) | V | `8C010EDC` TTcpSocket_dtor | certain |
| TTcpSocket | 1 | `open`(0) | V | `8C0107C0` TTcpSocket_open | certain |
| TTcpSocket | 2 | `close`(0) | V | `8C010934` TTcpSocket_close | probable |
| TTcpSocket | 3 | `recv`(0) | V | `8C010E54` TTcpSocket_recv | certain |
| TTcpSocket | 4 | `send`(1) | V | `8C010B54` TTcpSocket_send_cstr | certain |
| TTcpSocket | 5 | `send`(2) | V | `8C010BCC` TTcpSocket_send | certain |
| TTcpSocket |  | `stat`(0) |  | `8C0109C8` TTcpSocket_stat | certain |
| TTcpSocket |  | `some_stub`(0) |  | `8C010A18` TTcpSocket_some_stub | certain |
| TTcpSocket |  | `test_connection`(0) |  | `8C010A1C` TTcpSocket_test_connection | probable |
| TTcpSocket |  | `notify`(2) |  | `8C010DE0` TTcpSocket_notify | certain |
| TProtocol |  | `operator_delete`(1) | inline | non retrouvee (inline) | - |
| TProtocol |  | `TProtocol`(6) |  | `8C02CC88` TProtocol_ctor | certain |
| TProtocol | 0 | `~TProtocol`(0) | V | `8C02D110` TProtocol_dtor | probable |
| TProtocol | 1 | `run_task`(0) | V | `8C02D158` TProtocol_run_task | certain |
| TProtocol | 2 | `send`(2) | V | `8C02D224` TProtocol_send | probable |
| TProtocol |  | `some_stub`(0) |  | non retrouvee (merged) | - |
| TProtocol |  | `handle_command`(1) |  | `8C02D368` TProtocol_handle_command | certain |
| TProtocol |  | `parse_packet`(0) |  | `8C02D238` TProtocol_parse_packet | certain |
| TProtocol |  | `seq_jump`(2) |  | `8C02E324` TProtocol_seq_jump | certain |
| TProtocol |  | `recv_error`(1) |  | `8C02DAC4` TProtocol_recv_error | certain |
| TProtocol |  | `recv_text`(1) |  | `8C02DB28` TProtocol_recv_text | certain |
| TProtocol |  | `recv_regist`(1) |  | `8C02DB60` TProtocol_recv_regist | certain |
| TProtocol |  | `recv_login`(1) |  | `8C02DBCC` TProtocol_recv_login | certain |
| TProtocol |  | `recv_logout`(1) |  | `8C02DD30` TProtocol_recv_logout | certain |
| TProtocol |  | `recv_chat`(1) |  | `8C02DD8C` TProtocol_recv_chat | certain |
| TProtocol |  | `recv_dir_list`(1) |  | `8C02DDC8` TProtocol_recv_dir_list | certain |
| TProtocol |  | `recv_game_list`(1) |  | `8C02DE60` TProtocol_recv_game_list | certain |
| TProtocol |  | `recv_text_list`(1) |  | `8C02DEF8` TProtocol_recv_text_list | certain |
| TProtocol |  | `recv_start_game`(1) |  | `8C02DF90` TProtocol_recv_start_game | certain |
| TProtocol |  | `recv_start_game3`(1) |  | `8C02E098` TProtocol_recv_start_game3 | certain |
| TProtocol |  | `recv_start_lobby2`(1) |  | `8C02E0F0` TProtocol_recv_start_lobby2 | certain |
| TProtocol |  | `recv_banner`(1) |  | `8C02E154` TProtocol_recv_banner | certain |
| TProtocol |  | `recv_banner_head`(1) |  | `8C02E168` TProtocol_recv_banner_head | certain |
| TProtocol |  | `recv_download_head`(1) |  | `8C02E17C` TProtocol_recv_download_head | certain |
| TProtocol |  | `recv_vm_download_head`(1) |  | `8C02E1B4` TProtocol_recv_vm_download_head | certain |
| TProtocol |  | `recv_vm_download`(1) |  | `8C02E1EC` TProtocol_recv_vm_download | certain |
| TProtocol |  | `recv_download`(1) |  | `8C02E224` TProtocol_recv_download | certain |
| TProtocol |  | `recv_upload`(1) |  | `8C02E25C` TProtocol_recv_upload | certain |
| TProtocol |  | `recv_message`(1) |  | `8C02E270` TProtocol_recv_message | certain |
| TProtocol |  | `recv_port`(1) |  | `8C02E2A8` TProtocol_recv_port | certain |
| TProtocol |  | `recv_battle_data`(1) |  | `8C02E3D4` TProtocol_recv_battle_data | certain |
| TProtocol |  | `recv_system_file`(1) |  | `8C02E3E8` TProtocol_recv_system_file | certain |
| TProtocol |  | `recv_pso_data`(1) |  | `8C02E3FC` TProtocol_recv_pso_data | probable |
| TProtocol |  | `recv_pso_data_long`(1) |  | `8C02E414` TProtocol_recv_pso_data_long | certain |
| TProtocol |  | `recv_generate_id`(1) |  | `8C02E44C` TProtocol_recv_generate_id | certain |
| TProtocol |  | `recv_room_info`(1) |  | `8C02E494` TProtocol_recv_room_info | certain |
| TProtocol |  | `recv_user_ans`(1) |  | `8C02E540` TProtocol_recv_user_ans | certain |
| TProtocol |  | `recv_ping`(1) |  | `8C02E578` TProtocol_recv_ping | certain |
| TProtocol |  | `recv_chat_message`(1) |  | `8C02E5B8` TProtocol_recv_chat_message | certain |
| TProtocol |  | `recv_quest_menu_list`(1) |  | `8C02E5F0` TProtocol_recv_quest_menu_list | probable |
| TProtocol |  | `recv_quest_menu_info`(1) |  | `8C02E608` TProtocol_recv_quest_menu_info | probable |
| TProtocol |  | `recv_quest_list`(1) |  | `8C02E620` TProtocol_recv_quest_list | certain |
| TProtocol |  | `recv_quest_info`(1) |  | `8C02E6B0` TProtocol_recv_quest_info | probable |
| TProtocol |  | `recv_emergency_call`(1) |  | `8C02E6C8` TProtocol_recv_emergency_call | certain |
| TProtocol |  | `recv_burst_game`(1) |  | `8C02F43C` TProtocol_recv_burst_game | certain |
| TProtocol |  | `recv_exit_game`(1) |  | `8C02F47C` TProtocol_recv_exit_game | certain |
| TProtocol |  | `recv_burst_lobby`(1) |  | `8C02F4BC` TProtocol_recv_burst_lobby | certain |
| TProtocol |  | `recv_exit_lobby`(1) |  | `8C02F4F8` TProtocol_recv_exit_lobby | certain |
| TProtocol |  | `recv_pso_regist_connect`(1) |  | `8C02F534` TProtocol_recv_pso_regist_connect | certain |
| TProtocol |  | `recv_pso_regist_check`(1) |  | `8C02F63C` TProtocol_recv_pso_regist_check | certain |
| TProtocol |  | `send_regist`(0) |  | `8C02E700` TProtocol_send_regist | certain |
| TProtocol |  | `send_login2`(1) |  | `8C02E7A8` TProtocol_send_login2 | certain |
| TProtocol |  | `send_login3`(0) |  | `8C02E868` TProtocol_send_login3 | certain |
| TProtocol |  | `send_logout`(0) |  | `8C02E910` TProtocol_send_logout | certain |
| TProtocol |  | `send_chat`(2) |  | `8C02E95C` TProtocol_send_chat | certain |
| TProtocol |  | `send_action`(3) |  | `8C02EA04` TProtocol_send_action | certain |
| TProtocol |  | `send_action`(4) |  | `8C02EB7C` TProtocol_send_action_flags | probable |
| TProtocol |  | `send_info`(1) |  | `8C02ED00` TProtocol_send_info | certain |
| TProtocol |  | `send_game_list`(0) |  | `8C02ED60` TProtocol_send_game_list | certain |
| TProtocol |  | `send_text_list`(0) |  | `8C02EDAC` TProtocol_send_text_list | certain |
| TProtocol |  | `send_chara_data_v2`(6) |  | `8C02EDF8` TProtocol_send_chara_data_v2 | certain |
| TProtocol |  | `send_update_chara_data_v2`(6) |  | `8C02EF5C` TProtocol_send_update_chara_data_v2 | certain |
| TProtocol |  | `send_pso_data`(2) |  | `8C02F0C4` TProtocol_send_pso_data | certain |
| TProtocol |  | `send_pso_data2`(3) |  | `8C02F138` TProtocol_send_pso_data2 | certain |
| TProtocol |  | `send_pso_data_long2`(3) |  | `8C02F1B0` TProtocol_send_pso_data_long2 | certain |
| TProtocol |  | `send_room_change`(1) |  | `8C02F290` TProtocol_send_room_change | certain |
| TProtocol |  | `send_find_user`(2) |  | `8C02F304` TProtocol_send_find_user | certain |
| TProtocol |  | `send_create_game`(6) |  | `8C02F374` TProtocol_send_create_game | certain |
| PSOEncryption |  | `PSOEncryption`(0) |  | non retrouvee (absent) | - |
| PSOEncryption | 0 | `update_stream`(0) | pure | non retrouvee (pure) | - |
| PSOEncryption | 1 | `~PSOEncryption`(0) | V | non retrouvee (absent) | - |
| PSOEncryption | 2 | `init`(1) | pure | non retrouvee (pure) | - |
| PSOEncryption | 3 | `next`(0) | pure | non retrouvee (pure) | - |
| PSOV3Encryption |  | `PSOV3Encryption`(0) |  | non retrouvee (merged) | - |
| PSOV3Encryption | 0 | `update_stream`(0) | V | `8C038148` PSOV2Encryption_update_stream | probable |
| PSOV3Encryption | 1 | `~PSOV3Encryption`(0) | V | non retrouvee (absent) | - |
| PSOV3Encryption | 2 | `init`(1) | V | `8C0380D0` PSOV2Encryption_init | certain |
| PSOV3Encryption | 3 | `next`(0) | V | `8C038194` PSOV2Encryption_next | probable |
| PSOV3EncryptionTCP |  | `PSOV3EncryptionTCP`(0) |  | `8C0380A0` PSOV2Encryption_ctor | probable |
| PSOV3EncryptionTCP |  | `~PSOV3EncryptionTCP`(0) |  | non retrouvee (absent) | - |
| PSOV3EncryptionTCP |  | `reset`(1) |  | non retrouvee (merged) | - |
| PSOV3EncryptionTCP |  | `encrypt`(2) |  | `8C0381FC` PSOV2Encryption_encrypt | probable |
| TMenuList |  | `bswap`(0) | inline | non retrouvee (inline) | - |

## Annexe B — Méthodes pso-gc non retrouvées (générée)

| Methode | Raison | Detail |
|---|---|---|
| `TObject::allow_rendering_shadows/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::disallow_rendering_shadows/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::clear_flag_9/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::set_flag_9/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::get_flag_9/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::allow_rendering/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::disallow_rendering/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::clear_flag_3/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::set_flag_3/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::toggle_flag_3/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::queue_destruction/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TObject::operator_new/1` | fusionnee dans une autre fonction sur DC | heap_alloc(obj_heap) appele directement aux sites d'allocation |
| `TObject::operator_delete/1` | fusionnee dans une autre fonction sur DC | heap_free(obj_heap) inline dans chaque destructeur |
| `TObject::queue_destruction_for_each_node/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TObject::render_nodes2/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | aucun parcours testant BIT_9 0x200 |
| `TObject::empty_func/0` | fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique |  |
| `TObject::empty_func2/0` | fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique |  |
| `TObject::get_node_count/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TObject::toggle_flag_9_if_flag_10_is_clear/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::render_screen_overlay/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | le moteur DC n'a pas les passes de rendu GC |
| `TMainTask::some_empty_func/0` | fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique |  |
| `TMainTask::tl_02_toggle_flag_3/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::tl_02_clear_flag_3/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::empty_render_screen_overlay_func/0` | fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique |  |
| `TMainTask::run_tl_camera_tasks/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::unused_render_func/0` | fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique |  |
| `TMainTask::render_objects/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | TMainTask::render DC = render_nodes direct |
| `TMainTask::render_ui/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::render_particle_effects/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::render_effects/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::render_geometry/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::func_80228bbc/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::func_80228c44/1` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::func_80228dbc/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::render_clipout_and_fade/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) |  |
| `TMainTask::init_main_task/0` | fusionnee dans une autre fonction sur DC | dans TMainTask_ctor (8C033498) |
| `THeap::operator_delete/1` | fusionnee dans une autre fonction sur DC | free() inline dans THeap_dtor |
| `TSocket::open/0` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `TSocket::close/0` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `TSocket::recv/0` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `TSocket::send/1` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `TSocket::send/2` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `TTcpSocket::TTcpSocket/1` | fusionnee dans une autre fonction sur DC | constructeur inline (dans TProtocol_ctor) |
| `TProtocol::operator_delete/1` | methode inline de l'en-tete: pas de fonction separee attendue |  |
| `TProtocol::some_stub/0` | fusionnee dans une autre fonction sur DC | remplace par l'appel virtuel du slot 3 (TProtocol_render_shadows vide) |
| `PSOEncryption::PSOEncryption/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | pas de classe de base virtuelle sur DC |
| `PSOEncryption::update_stream/0` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `PSOEncryption::~PSOEncryption/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | pas de vtable sur DC |
| `PSOEncryption::init/1` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `PSOEncryption::next/0` | virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC) |  |
| `PSOV3Encryption::PSOV3Encryption/0` | fusionnee dans une autre fonction sur DC | dans PSOV2Encryption_ctor |
| `PSOV3Encryption::~PSOV3Encryption/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | pas de destructeur appele sur DC |
| `PSOV3EncryptionTCP::~PSOV3EncryptionTCP/0` | aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens) | pas de destructeur appele sur DC |
| `PSOV3EncryptionTCP::reset/1` | fusionnee dans une autre fonction sur DC | le ctor DC appelle init(0) directement |
| `TMenuList::bswap/0` | methode inline de l'en-tete: pas de fonction separee attendue |  |

55 methodes non retrouvees, 114 methodes pso-gc reliees a du code DC.

## Annexe C — Entrées par règle, journal et table, avec leurs indices vérifiés (générée)

La propagation (2 395 entrées) est dans `symbols/method-names.csv`.

| Adresse | Nom | Couche | Confiance | Justification |
|---|---|---|---|---|
| `8C010514` | TSocket_ctor | regle | certain | charge vtable_TSocket; appelle TObject_ctor; champ +0x24; champ +0x26 |
| `8C0105B4` | TSocket_resolve_domain | regle | certain | constante 0x2e; appel virtuel slot 4; appelee par 8C02FE0C |
| `8C0106F8` | TSocket_set_ip_address | regle | certain | champ +0x20; champ +0x23; appelee par TProtocol_send_login3 |
| `8C010728` | TSocket_set_port | regle | certain | champ +0x24; appelee par TProtocol_send_login3 |
| `8C010748` | TSocket_set_src_port | regle | probable | champ +0x26 |
| `8C010768` | TSocket_packet_cursor | regle | speculative | champ +0x2e |
| `8C010778` | TSocket_next | regle | certain | champ +0x2c; champ +0x2e; appelee par TProtocol_parse_packet |
| `8C0107B4` | TSocket_is_empty | regle | certain | champ +0x2c; appelee par TProtocol_parse_packet |
| `8C0107C0` | TTcpSocket_open | regle | certain | constante 0x78; appelle TTcpSocket_stat; appelle TTcpSocket_some_stub; reference 8C2EDB48 |
| `8C010934` | TTcpSocket_close | regle | probable | reference 8C2EDB48; constante -1 |
| `8C0109C8` | TTcpSocket_stat | regle | certain | appelee par slot 5 de vtable_TTcpSocket; constante 0x884 |
| `8C010A18` | TTcpSocket_some_stub | regle | certain | corps vide (rts); appelee par slot 5 de vtable_TTcpSocket; appelee par slot 1 de vtable_TProtocol |
| `8C010A1C` | TTcpSocket_test_connection | regle | probable | constante 0x708; constante 0xfff; constante 0x884 |
| `8C010B54` | TTcpSocket_send_cstr | regle | certain | appelle 8C12B4B0; appel virtuel slot 6 |
| `8C010BCC` | TTcpSocket_send | regle | certain | appelle PSOV2Encryption_encrypt; appel virtuel slot 6 |
| `8C010DE0` | TTcpSocket_notify | regle | certain | referencee par slot 7 de vtable_TTcpSocket; reference 8C2EDB48 |
| `8C010E54` | TTcpSocket_recv | regle | certain | constante 0x800; appelle 8C12BC64 |
| `8C010EDC` | TTcpSocket_dtor | regle | certain | appel virtuel slot 6; charge vtable_TSocket |
| `8C010FAC` | TUdpSocket_open | regle | probable | slot 5 de vtable_TUdpSocket |
| `8C01103C` | TUdpSocket_close | regle | probable | slot 6 de vtable_TUdpSocket |
| `8C0110A0` | TUdpSocket_send_cstr | regle | probable | slot 8 de vtable_TUdpSocket |
| `8C0110FC` | TUdpSocket_send | regle | probable | slot 9 de vtable_TUdpSocket |
| `8C011148` | TUdpSocket_recv | regle | probable | slot 7 de vtable_TUdpSocket |
| `8C01116C` | TUdpSocket_dtor | regle | probable | slot 0 de vtable_TUdpSocket |
| `8C0111C4` | TObject_run_task | regle | probable | corps vide (rts) |
| `8C0111C8` | TObject_render | regle | probable | corps vide (rts) |
| `8C0111CC` | TObject_render_shadows | regle | probable | corps vide (rts) |
| `8C0111D0` | TSocket_dtor | regle | certain | charge vtable_TSocket; appelle TObject_dtor |
| `8C02CC88` | TProtocol_ctor | regle | certain | charge vtable_TProtocol; charge vtable_TTcpSocket; appelle TSocket_ctor; appelle 8C12B538 |
| `8C02D110` | TProtocol_dtor | regle | probable | appelle TTcpSocket_dtor |
| `8C02D154` | TProtocol_render_shadows | regle | probable | corps vide (rts) |
| `8C02D158` | TProtocol_run_task | regle | certain | appelle TProtocol_parse_packet; chaine 'Disconnect..'; appel virtuel slot 6 |
| `8C02D218` | TProtocol_log | regle | probable | appelle TObject_log |
| `8C02D224` | TProtocol_send | regle | probable | appelle TTcpSocket_send |
| `8C02D238` | TProtocol_parse_packet | regle | certain | appelee par slot 1 de vtable_TProtocol; appelle TProtocol_handle_command; constante 0x1d; constante 0x8000 |
| `8C02D368` | TProtocol_handle_command | regle | certain | appelee par TProtocol_parse_packet; table de methodes contenant 8C02DAC4; appel virtuel slot 4 |
| `8C02DAC4` | TProtocol_recv_error | journal | certain | chaine 'RcvError'; appel virtuel slot 4; table de dispatch: commande(s) 01 |
| `8C02DB28` | TProtocol_recv_text | journal | certain | chaine 'RcvText'; appel virtuel slot 4; table de dispatch: commande(s) 1A |
| `8C02DB60` | TProtocol_recv_regist | journal | certain | chaine 'RcvRegist'; appel virtuel slot 4; table de dispatch: commande(s) 03 |
| `8C02DBCC` | TProtocol_recv_login | journal | certain | chaine 'RcvLogin'; appel virtuel slot 4; table de dispatch: commande(s) 04 |
| `8C02DD30` | TProtocol_recv_logout | journal | certain | chaine 'RcvLogOut'; appel virtuel slot 4; table de dispatch: commande(s) 05 |
| `8C02DD8C` | TProtocol_recv_chat | journal | certain | chaine 'RcvChat'; appel virtuel slot 4; table de dispatch: commande(s) 06 |
| `8C02DDC8` | TProtocol_recv_dir_list | journal | certain | chaine 'RcvDirList'; appel virtuel slot 4; table de dispatch: commande(s) 07/A0/A1 |
| `8C02DE60` | TProtocol_recv_game_list | journal | certain | chaine 'RcvGameList'; appel virtuel slot 4; table de dispatch: commande(s) 08 |
| `8C02DEF8` | TProtocol_recv_text_list | journal | certain | chaine 'RcvTextList'; appel virtuel slot 4; table de dispatch: commande(s) 1F |
| `8C02DF90` | TProtocol_recv_start_game | journal | certain | chaine 'RcvStartGame'; appel virtuel slot 4; table de dispatch: commande(s) 0E |
| `8C02E098` | TProtocol_recv_start_game3 | journal | certain | chaine 'RcvStartGame3'; appel virtuel slot 4; table de dispatch: commande(s) 64 |
| `8C02E0F0` | TProtocol_recv_start_lobby2 | journal | certain | chaine 'RcvStartLobby2'; appel virtuel slot 4; table de dispatch: commande(s) 67 |
| `8C02E154` | TProtocol_recv_banner | journal | certain | chaine 'RcvBaner'; appel virtuel slot 4; table de dispatch: commande(s) 12 |
| `8C02E168` | TProtocol_recv_banner_head | journal | certain | chaine 'RcvBanerHead'; appel virtuel slot 4; table de dispatch: commande(s) 16 |
| `8C02E17C` | TProtocol_recv_download_head | journal | certain | chaine 'RcvDownLoadHead'; appel virtuel slot 4; table de dispatch: commande(s) 44 |
| `8C02E1B4` | TProtocol_recv_vm_download_head | journal | certain | chaine 'RcvVMDownLoadHead'; appel virtuel slot 4; table de dispatch: commande(s) A6 |
| `8C02E1EC` | TProtocol_recv_vm_download | journal | certain | chaine 'RcvVMDownLoad'; appel virtuel slot 4; table de dispatch: commande(s) A7 |
| `8C02E224` | TProtocol_recv_download | journal | certain | chaine 'RcvDownLoad'; appel virtuel slot 4; table de dispatch: commande(s) 13 |
| `8C02E25C` | TProtocol_recv_upload | journal | certain | chaine 'RcvUpLoad'; appel virtuel slot 4; table de dispatch: commande(s) 14 |
| `8C02E270` | TProtocol_recv_message | journal | certain | chaine 'RcvMessage'; appel virtuel slot 4; table de dispatch: commande(s) 11 |
| `8C02E2A8` | TProtocol_recv_port | journal | certain | chaine 'RcvPort'; appel virtuel slot 4; table de dispatch: commande(s) 19 |
| `8C02E324` | TProtocol_seq_jump | journal | certain | chaine 'SeqJump'; appel virtuel slot 4; appelee par 8C21809C |
| `8C02E3D4` | TProtocol_recv_battle_data | journal | certain | chaine 'RcvBattleData'; appel virtuel slot 4; table de dispatch: commande(s) 1B |
| `8C02E3E8` | TProtocol_recv_system_file | journal | certain | chaine 'RcvSystemFile'; appel virtuel slot 4; table de dispatch: commande(s) 1C |
| `8C02E3FC` | TProtocol_recv_pso_data | table | probable | table de dispatch: commande(s) 60/62 |
| `8C02E414` | TProtocol_recv_pso_data_long | journal | certain | chaine 'RcvPsoDataLong'; appel virtuel slot 4; table de dispatch: commande(s) 6C/6D |
| `8C02E44C` | TProtocol_recv_generate_id | journal | certain | chaine 'RcvGenerateID'; appel virtuel slot 4; table de dispatch: commande(s) 80 |
| `8C02E494` | TProtocol_recv_room_info | journal | certain | chaine 'RcvRoomInfo'; appel virtuel slot 4; table de dispatch: commande(s) 83 |
| `8C02E540` | TProtocol_recv_user_ans | journal | certain | chaine 'RcvUserAns'; appel virtuel slot 4; table de dispatch: commande(s) 41 |
| `8C02E578` | TProtocol_recv_ping | journal | certain | chaine 'RcvPing'; appel virtuel slot 4; table de dispatch: commande(s) 1D |
| `8C02E5B8` | TProtocol_recv_chat_message | journal | certain | chaine 'RcvChatMessage'; appel virtuel slot 4; table de dispatch: commande(s) 81 |
| `8C02E5F0` | TProtocol_recv_quest_menu_list | table | probable | table de dispatch: commande(s) A2 |
| `8C02E608` | TProtocol_recv_quest_menu_info | table | probable | table de dispatch: commande(s) A3 |
| `8C02E620` | TProtocol_recv_quest_list | journal | certain | chaine 'RcvQuestList'; appel virtuel slot 4; table de dispatch: commande(s) A4 |
| `8C02E6B0` | TProtocol_recv_quest_info | table | probable | table de dispatch: commande(s) A5 |
| `8C02E6C8` | TProtocol_recv_emergency_call | journal | certain | chaine 'RcvEmergencyCall'; appel virtuel slot 4; table de dispatch: commande(s) B0 |
| `8C02E700` | TProtocol_send_regist | journal | certain | chaine 'SndRegist'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02E7A8` | TProtocol_send_login2 | journal | certain | chaine 'SndLogin2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02E868` | TProtocol_send_login3 | journal | certain | chaine 'SndLogin3'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02E910` | TProtocol_send_logout | journal | certain | chaine 'SndLogout'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02E95C` | TProtocol_send_chat | journal | certain | chaine 'SndChat'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02EA04` | TProtocol_send_action | journal | certain | chaine 'SndAction'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02EB7C` | TProtocol_send_action_flags | journal | probable | chaine 'SndAction'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02ED00` | TProtocol_send_info | journal | certain | chaine 'SndInfo'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02ED60` | TProtocol_send_game_list | journal | certain | chaine 'SndGameList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02EDAC` | TProtocol_send_text_list | journal | certain | chaine 'SndTextList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02EDF8` | TProtocol_send_chara_data_v2 | journal | certain | chaine 'SndCharaDataV2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02EF5C` | TProtocol_send_update_chara_data_v2 | journal | certain | chaine 'SndUpdateCharaDataV2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F0C4` | TProtocol_send_pso_data | journal | certain | chaine 'SndPsoData'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F138` | TProtocol_send_pso_data2 | journal | certain | chaine 'SndPsoData2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F1B0` | TProtocol_send_pso_data_long2 | journal | certain | chaine 'SndPsoDataLong2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F290` | TProtocol_send_room_change | journal | certain | chaine 'SndRoomChange'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F304` | TProtocol_send_find_user | journal | certain | chaine 'SndFindUser'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F374` | TProtocol_send_create_game | journal | certain | chaine 'SndCreateGame'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F43C` | TProtocol_recv_burst_game | journal | certain | chaine 'RcvBurstGame'; appel virtuel slot 4; table de dispatch: commande(s) 65 |
| `8C02F47C` | TProtocol_recv_exit_game | journal | certain | chaine 'RcvExitGame'; appel virtuel slot 4; table de dispatch: commande(s) 66 |
| `8C02F4BC` | TProtocol_recv_burst_lobby | journal | certain | chaine 'RcvBurstLobby'; appel virtuel slot 4; table de dispatch: commande(s) 68 |
| `8C02F4F8` | TProtocol_recv_exit_lobby | journal | certain | chaine 'RcvExitLobby'; appel virtuel slot 4; table de dispatch: commande(s) 69 |
| `8C02F534` | TProtocol_recv_pso_regist_connect | journal | certain | chaine 'RcvPsoRegistConnect'; appel virtuel slot 4; table de dispatch: commande(s) 91 |
| `8C02F63C` | TProtocol_recv_pso_regist_check | journal | certain | chaine 'RcvPsoRegistCheck'; appel virtuel slot 4; table de dispatch: commande(s) 18/90 |
| `8C02F684` | TProtocol_send_pso_regist | journal | probable | chaine 'SndPsoRegist'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F74C` | TProtocol_recv_pso_regist | journal | probable | chaine 'RcvPsoRegist'; appel virtuel slot 4; table de dispatch: commande(s) 92 |
| `8C02F794` | TProtocol_recv_recognition | journal | probable | chaine 'RcvRecognition'; appel virtuel slot 4; table de dispatch: commande(s) 95 |
| `8C02F7C4` | TProtocol_send_chat_message | journal | probable | chaine 'SndChatMessage'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F818` | TProtocol_send_ship_list | journal | probable | chaine 'SndShipList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F888` | TProtocol_send_block_list | journal | probable | chaine 'SndBlockList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F930` | TProtocol_send_save_count_check | journal | probable | chaine 'SndSaveCountCheck'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02F984` | TProtocol_recv_save_count_check | journal | probable | chaine 'RcvSaveCountCheck'; appel virtuel slot 4; table de dispatch: commande(s) 97 |
| `8C02F9C0` | TProtocol_send_quest_end | journal | probable | chaine 'SndQuestEnd'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FA10` | TProtocol_send_burst_end | journal | probable | chaine 'SndBurstEnd'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FA5C` | TProtocol_send_pso_dir_list | journal | probable | chaine 'SndPsoDirList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FAAC` | TProtocol_get_server_time | journal | probable | chaine 'GetServerTime'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FAFC` | TProtocol_recv_server_time | journal | probable | chaine 'RcvServerTime'; appel virtuel slot 4; table de dispatch: commande(s) B1 |
| `8C02FB34` | TProtocol_get_choice_list | journal | probable | chaine 'GetChoiceList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FB94` | TProtocol_recv_choice_list | journal | probable | chaine 'RcvChoiceList'; appel virtuel slot 4; table de dispatch: commande(s) C0 |
| `8C02FBCC` | TProtocol_put_choice_list | journal | probable | chaine 'PutChoiceList'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FC44` | TProtocol_send_choice_seq | journal | probable | chaine 'SndChoiceSeq'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FCBC` | TProtocol_recv_choice_ans | journal | probable | chaine 'RcvChoiceAns'; appel virtuel slot 4; table de dispatch: commande(s) C4 |
| `8C02FCF4` | TProtocol_recv_program_patch | journal | probable | chaine 'RcvProgramPatch'; appel virtuel slot 4; table de dispatch: commande(s) B2 |
| `8C02FE0C` | TProtocol_send_regist_check_v2 | journal | probable | chaine 'SndRegistCheckV2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C02FF24` | TProtocol_recv_pso_regist_connect_v2 | journal | probable | chaine 'RcvPsoRegistConnectV2'; appel virtuel slot 4; table de dispatch: commande(s) 17/9B |
| `8C0300C8` | TProtocol_recv_pso_regist_check_v2 | journal | probable | chaine 'RcvPsoRegistCheckV2'; appel virtuel slot 4; table de dispatch: commande(s) 9A |
| `8C030110` | TProtocol_recv_pso_connect_v2 | journal | probable | chaine 'RcvPsoConnectV2'; appel virtuel slot 4; table de dispatch: commande(s) 02 |
| `8C030358` | TProtocol_recv_pso_regist_v2 | journal | probable | chaine 'RcvPsoRegistV2'; appel virtuel slot 4; table de dispatch: commande(s) 9C |
| `8C0303A0` | TProtocol_send_pso_login_v2 | journal | probable | chaine 'SndPsoLoginV2'; appel virtuel slot 4; appel virtuel slot 9/5 |
| `8C030530` | TProtocol_recv_challenge_data | journal | probable | chaine 'RcvChallengeData'; appel virtuel slot 4; table de dispatch: commande(s) C5 |
| `8C0330E4` | TObject_ctor | regle | certain | charge vtable_TObject; champ +0x10; champ +0x14; champ +0xc |
| `8C03311C` | TObject_dtor | regle | certain | charge vtable_TObject; constante 0x20; appel virtuel slot 0; appelle THeap_heap_free |
| `8C0331C0` | TObject_delete_children | regle | certain | champ +0x14; appel virtuel slot 0; appelee par 8C105244 |
| `8C0331E4` | TObject_run_tasks | regle | certain | recursive; appelee par slot 1 de vtable_TMainTask; constante 0xf; constante 0x20; appel virtuel slot 1; appel virtuel slot 0 |
| `8C0332A4` | TObject_render_nodes | regle | certain | recursive; appelee par slot 2 de vtable_TMainTask; constante 0x10; appel virtuel slot 2 |
| `8C0332D8` | TObject_render_shadows_for_each_node | regle | probable | recursive; appel virtuel slot 3 |
| `8C0333FC` | TObject_set_parent | regle | certain | champ +0x8; champ +0xc; champ +0x10; champ +0x14; appelee par 8C0230E4 |
| `8C033470` | TObject_log | regle | probable | appelle 8C011EFC |
| `8C03347C` | TObject_all_parents_unqueued_for_destruction | regle | certain | champ +0x10; constante 0x1; appelee par 8C012FCC |
| `8C033498` | TMainTask_ctor | regle | certain | charge vtable_TMainTask; appelle TObject_ctor; appelle THeap_ctor; appelle THeap_heap_alloc; reference 8C4EA2E0; reference 8C45C984 |
| `8C0336C8` | TMainTask_dtor | regle | certain | appelle THeap_dtor; reference 8C4EA2E0; reference 8C4EA2E4 |
| `8C03373C` | TMainTask_run_task | regle | probable | appelle TObject_run_tasks |
| `8C0337CC` | TMainTask_render | regle | probable | appelle TObject_render_nodes |
| `8C03385C` | TMainTask_render_shadows | regle | probable | appelle 8C011F00 |
| `8C033878` | TMainTask_tl_delete_children | regle | probable | reference 8C45C984; appel virtuel slot 0 |
| `8C033980` | TMainTask_tl_clear_flag_3 | regle | probable | reference 8C45C984; constante -9 |
| `8C033A10` | TMainTask_tl_toggle_flag_3 | regle | probable | reference 8C45C984; constante 0x8 |
| `8C0380A0` | PSOV2Encryption_ctor | regle | probable | appelle PSOV2Encryption_init; appelee par TSocket_ctor |
| `8C0380D0` | PSOV2Encryption_init | regle | certain | constante 0x37; constante 0x15; appelle PSOV2Encryption_update_stream |
| `8C038148` | PSOV2Encryption_update_stream | regle | probable | appelee par PSOV2Encryption_init |
| `8C038194` | PSOV2Encryption_next | regle | probable | constante 0x37; constante 0x19 |
| `8C0381FC` | PSOV2Encryption_encrypt | regle | probable | appelee par slot 9 de vtable_TTcpSocket; appelle PSOV2Encryption_update_stream |
| `8C122A44` | THeap_operator_new | regle | probable | appelle 8C379C56; chargee a moins de 32 octets de 8C122A50 |
| `8C122A50` | THeap_ctor | regle | certain | appelle 8C379C56; appelle 8C12BC64; champ +0x8; chargee a moins de 32 octets de 8C122A44 |
| `8C122A98` | THeap_dtor | regle | probable | appelle 8C379D24; appelee par slot 0 de vtable_TMainTask |
| `8C122AC8` | THeap_heap_alloc | regle | certain | champ +0x4; champ +0x8; appelee par 8C122B0C |
| `8C122B0C` | THeap_heap_zalloc | regle | probable | appelle THeap_heap_alloc; appelle 8C12BC64 |
| `8C122B3C` | THeap_heap_free | regle | certain | champ +0x4; appelee par slot 0 de vtable_TObject |
