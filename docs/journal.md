# Journal de bord

Chronologie de tout ce qui a été tenté, réussi ou abandonné. Les documents
numérotés (`00-…` à `04-…`) donnent l'état consolidé. Ce journal garde le
cheminement, impasses comprises.

## 2026-10-16 — Session 1 : mise en place

**Lecture de l'existant** (`../pso-solo-enhancement`) : README, `project.md`,
`docs/pso-decompilation-research.md`, `docs/pso-v2-memory-layout.md`, notes
newserv. Acquis repris :

- pas de décompilation DC existante ; ressources : notes newserv (adresses
  DCv2USA de ~600 handlers), pso-gc (layouts C++), dc-re-ghidra (signatures
  SDK) ;
- l'exécutable est chiffré sur le disque, seuls les dumps RAM sont
  exploitables ;
- `TObject` : nom en +0, vtable en +0x18.

**Outils** : Ghidra 12.1.2 headless, Java 21 et Python 3.14 + numpy sont
présents. Manquent : binutils SH, le compilateur d'origine, et GDB avec cible
SH. Voir [00-tools](00-tools.md).

**Image de référence.**
1. Vérifié que `1ST_READ.BIN` et `2_DP.BIN` ne correspondent pas à la RAM
   au-delà de 0x2C octets (chiffrés).
2. Diff des 23 dumps (`tools/diff_dumps.py`) : les différences dans le code
   sont toutes des patchs newserv. `pso-ram.bin` est le seul vierge, il
   devient la référence (`tools/make_baserom.py`, sha1 `3a017973…`).
   Voir [01-source-image](01-source-image.md).

**Carte mémoire** par densité d'instructions : code du jeu
`8C010000–8C26C140`, vtables juste après, SDK à partir de `8C34D000`. Voir
[02-memory-map](02-memory-map.md).

**Classes.**
- *Impasse* : apparier nom et vtable dans les littéraux d'un même
  constructeur → 2 classes seulement (le nom n'est pas chargé par le
  constructeur de la classe).
- *Réussite* : apparier via les objets vivants des dumps → 185 classes. Il
  faut corriger le biais des objets libérés (vtable parente réinstallée par
  le destructeur) : on choisit la vtable la plus longue, puis la moins
  partagée, puis la majoritaire.
- Scan statique de toutes les vtables chargées par du code → 1 150 vtables.

Voir [03-classes-rtti](03-classes-rtti.md).

**Ghidra.** Import + auto-analyse (≈15 min), avec les labels newserv et
manuels injectés **avant** l'analyse (632 fonctions). Puis `ApplyVtables`
(1 150 vtables, 4 152 méthodes, dont **3 946 fonctions que l'auto-analyse
n'avait pas trouvées**), puis `DreamcastRE` (≈1 240 fonctions SDK
reconnues).

| État | Fonctions | Nommées |
|---|---|---|
| Après auto-analyse | 12 338 | 632 (5,1 %) |
| Après vtables + SDK | 16 298 | 6 002 (36,8 %), soit 29,4 % des octets de code |

Par zone, après vtables + SDK : code du jeu 4 830 / 12 823 ; SDK
1 169 / 3 469.

Attention : un nom `Classe_vNN` est un nom *structurel*. Il dit à quelle
classe et à quel slot appartient la méthode, pas ce qu'elle fait.

**Export C** complet dans `build/decomp/` (`ExportDecomp.java`) : 16 298 fonctions décompilées, 0 échec, 54 fichiers (un par bloc de 64 Kio), 25 Mo.

### Prochaines étapes identifiées

1. Nommer les ~1 000 vtables anonymes : constructeurs (colonne
   `installers`) et chaîne des destructeurs → arbre d'héritage complet.
2. Nommer les slots de vtable au-delà de 0–3 grâce à pso-gc et au dump BB
   (méthodes communes de `TObjPlayer`, `TObjEnemy`, `TItem`…).
3. Déterminer le compilateur (GCC ou SHC), décisif pour viser du *matching*.
4. Appliquer des types : structures `TObject`, `TObjPlayer` (offsets connus
   par newserv et nos sessions), signatures des handlers 6x avec les structs
   de `newserv/src/CommandFormats.hh`.
5. Découper le code du jeu en unités de traduction : frontières de fichiers,
   détectées par l'alignement et les literal pools.

## 2026-10-16 — Session 1 (suite) : speckit, phase 2

- Installation de speckit par l'utilisateur. Constitution v1.0.0 ratifiée
  (`.specify/memory/constitution.md`) : reproductibilité, traçabilité des symboles
  (provenance + confiance), vérification empirique, respect des noms établis, documentation
  des impasses, commits atomiques. Elle impose aussi la règle « un seul écrivain par projet
  Ghidra ».
- Spec, plan, recherche, contrats et tâches de la phase 2 :
  `specs/001-naming-typing-coverage/`.
- **Découverte (research R2)** : `8C01E920` n'est pas `init_from_chardata` mais le
  **constructeur** de `TObjPlayer`. Il appelle le constructeur parent `8C043774` puis
  installe sa vtable. Label corrigé (`TObjPlayer_ctor`).
- **Fondation (research R1)** : carte mémoire avec permissions + FPSCR fixé, ce qui donne
  0 `in_FPSCR_SZ` et des appels directs. Détails dans [02-memory-map](02-memory-map.md).
  Couverture après reconstruction : 6 004 / 16 196 fonctions nommées (37,1 %),
  `symbols/coverage-history.csv`.
- binutils SH (AUR `sh-elf-binutils` 2.45.1) installés par l'utilisateur. Le `gdb` système
  gère SH4.
- Sous-agent US3 (compilateur) lancé en parallèle de la fondation : il n'a besoin que de
  la baserom.
- **US3 (sous-agent) terminé** : le cœur du jeu est compilé par Metrowerks CodeWarrior for
  Dreamcast (`probable`). GCC est exclu (`certain`), SHC est exclu pour le cœur. L'hypothèse de
  phase 1, « bibliothèques SDK = builds GCC », était **fausse** : ce sont des builds SHC au
  format ELF. Le matching est irréaliste sans CodeWarrior DC. Détails :
  [07-compiler](07-compiler.md). 10 labels de runtime proposés
  (`symbols/compiler-runtime-labels.txt`, `probable`).
- *Incident de méthode* : le commit de fondation (`git add -A tools`) a embarqué une version
  intermédiaire du script d'un sous-agent encore en cours. Règle adoptée : pendant que des
  sous-agents tournent, ne commiter que des chemins explicites.
- **Recherche CodeWarrior (sous-agent)** : CodeWarrior for Dreamcast est un **composant du
  Katana SDK** depuis R7 (compilateur `mwshc` 2.4 dans R10.1). Un projet public,
  finalbillybong/pso_ver2_dc_decomp, décompile déjà PSO Ver.2 (PAL) avec `mwshc` 2.4 sous
  wibo, et annonce des fonctions identiques à l'octet, ce qui conforte l'étude 07 de façon
  indépendante. Indice vérifié dans notre image : la chaîne
  `syStartCw Ver 1.17 Build:Dec 01 1999` en `8C400111` (le sous-agent avait écrit `8C410111`,
  corrigé). Aucun binaire téléchargé : décision laissée à l'utilisateur. Rapport :
  [09-codewarrior-search](09-codewarrior-search.md).
- **US2 (sous-agent) terminé** : 6 classes de pso-gc retrouvées avec leur vtable DC
  (TObject `8C26CAA4`, TMainTask `8C26CA88`, TProtocol `8C26C9A0`, TTcpSocket `8C26C464`,
  TUdpSocket `8C26C434`, TSocket `8C26C494`), plus THeap et le chiffrement sans vtable.
  114 méthodes reliées, 55 non retrouvées avec leur raison. Découvertes :
  - le slot 4 de TObject est `log()`, virtuel sur DC ;
  - chaque méthode de TProtocol écrit son nom SEGA dans le journal, ce qui fournit une
    deuxième source de noms ;
  - le nom `render_shadows` du slot 3 est douteux sur DC.

  `symbols/method-names.csv` est commité dans son état de livraison. Il dépend de la
  hiérarchie d'US1, encore en cours, et sera régénéré à l'intégration (T026). Le gain mesuré
  par le sous-agent sur sa copie est de +1 551 noms sémantiques.
- **US4 (sous-agent) terminé** : 224 structures. `commands.h` est généré depuis
  `CommandFormats.hh` par `tools/gen_types.py`, et une structure n'est émise que si sa taille
  calculée égale celle que newserv affirme. Il y a 592 signatures : 146 `sub6x`, 55 `cmd`,
  369 `qop` lus dans la table de dispatch DC en `8C3235C8`, et 22 méthodes. `this` est typé sur
  97 méthodes. Vérifié par l'agent principal : `check_types.py` donne 0 erreur et
  `gen_types.py --check` est identique.

  Résultats nouveaux :
  - la taille de `TObjPlayer` est 0xC7C ;
  - TProtocol contient une table de 46 callbacks de réception en +0xB120 ;
  - le DC v2 accepte le format 0x18 de 6x60.

  Correction de `DecompileAt.java`, signalée par le sous-agent : il ne passait pas de
  `DecompileOptions`, donc `decomp.sh` ne repliait pas les constantes. C'est corrigé.
- **US1 (sous-agent) terminé** : le nom de classe vient d'un pointeur global
  `g_<Classe>_name`, que le constructeur copie en `+0x00` après avoir installé sa vtable.
  Preuve : `TObjPlayer_ctor`, en `8C01EDB8`/`8C01EDD2`. Le constructeur de `TObject` sur DC
  n'écrit jamais `m_name`, contrairement à GC. Cela explique les « noms résiduels » qui
  biaisaient la phase 1.

  Résultats :
  - 858/1150 vtables nommées (contre 149) ;
  - 1 134 vtables avec parent ;
  - 0 cycle ;
  - accord de 96,6 % avec la phase 1, et les 5 désaccords sont tous expliqués ;
  - 0 objet des dumps contredit la hiérarchie (9 905 objets testés).

  Validé par l'agent principal : `--validate` sort avec 0, et le CSV a le même md5 sur deux
  exécutions. `method-names.csv` a été régénéré avec cette hiérarchie (+1 553 sémantiques
  annoncés par l'outil). Détails : [05-class-hierarchy](05-class-hierarchy.md).
- **Étude du projet PAL** (`finalbillybong/pso_ver2_dc_decomp`) à la demande de
  l'utilisateur, avant toute décision sur `mwshc` : [10-pal-project](10-pal-project.md). Il
  fait du matching avec `mwshc` 2.4, couvre 15,2 % de l'image et n'a pas de licence. Son image
  est décodée depuis le disque.
- Essai de `newserv decrypt-dcv2-executable --simple` sur une copie de `2_DP.BIN` (EP) :
  **échec**, clé `00000000` et sortie identique à l'entrée. Ce n'est pas le bon fichier ni le
  bon mode. Piste ouverte.
- **Reconstruction intégrée de la phase 2** : 6 987/16 407 fonctions nommées (42,6 %,
  37,2 % des octets), 4 496 sémantiques (contre 2 225), 2 491 structurelles, 858/1150 vtables
  nommées, 592 signatures. `ApplyTypes` type `this` sur 511 méthodes.
- **Décision de l'utilisateur** : récupérer `mwshc` pour **vérifier seulement**, hors du
  dépôt, et rester indépendant du projet PAL (s'en inspirer sans réutiliser son code non
  licencié).
- `mwshc` 2.4 a été récupéré depuis `Kochise/dreamcast-docs` (commit `58027aeb…`, son sha256
  est identique à celui du projet PAL), avec wibo 1.2.0 (hash de release vérifié).
  `tools/mwshc.sh -version` répond : Metrowerks, Version 2.4 (Engineering Build), Mar 21 2000.
- **Vérification** : `TItemObj::get_count`/`remove_count`/`add_count` (`8C0E7640`,
  `8C0E76D4`, `8C0E7714`) sont **identiques à l'octet près** (144 octets, 0 masqué). Contrôle
  négatif : 0/3 en `-O0`/`-O1`. Le compilateur passe à `certain`. Outil :
  `tools/mw_compare.py`. Détails : [11-mwshc-verification](11-mwshc-verification.md).
- Impasses de l'outillage : `-c` signifie autre chose, un chemin absolu est pris pour une
  option, et il y a une section `.text` par fonction. Tout est documenté dans 11.

## 2026-10-16 — Phase 3 (speckit `002-functions-globals-proof`)

- Spec, plan, recherche, contrats et tâches : `specs/002-functions-globals-proof/`.
- Mesure de départ (`phase3-start`) : 42,6 % de fonctions nommées, 4 496 sémantiques.
- Quatre sous-agents lancés en parallèle, chacun sur sa copie `build/ghidra-p3-N` :
  - US1 : noms de fonctions non virtuelles ;
  - US2 : globales typées ;
  - US3 : suite de preuves `mwshc` ;
  - US4 : image depuis le disque.
- **US4 (sous-agent) : succès.** L'exécutable du jeu est `DP_ADDRESS.JPN`, chiffré par l'EP
  avec un XOR 32 bits (clé `0010241C`). `2_DP.BIN` est Dream Passport 2, ce qui explique
  l'échec de l'essai précédent. Vérifié par l'agent principal : sha1 reproduit (`4beee732…`),
  code et vtables identiques à l'octet près à la baserom. Les différences sont toutes classées :
  système, état d'exécution, `.bss`, 0 inexpliquée.
  - **Correction d'une erreur de la phase 1** : « le code n'existe qu'en RAM » était faux
    (`docs/01` et `docs/10` annotés).
  - **Décision d'intégration** (écart assumé par rapport à T019) : la baserom **reste issue du
    dump**. Les heuristiques (vtables vivantes, garde-fou mémoire) comparent image et dumps
    dans un même état. L'image disque est décodée à chaque reconstruction, quand la piste est
    disponible, et sert de second garde-fou : 120 variables de `sdk_text` qui avaient la même
    valeur dans tous les dumps ne sont plus traitées comme des constantes (49 îlots `rw-` au
    lieu de 31).
- **US3 (sous-agent) terminé**, rejoué par l'agent principal (`tools/run_proofs.sh` sort avec
  0 en 0,6 s) :
  - 20 fonctions recompilées et identiques à l'octet (TObject ×9, handlers joueur ×7,
    TItemObj ×3, TItemList ×1) ;
  - 44 fonctions du runtime identiques à `MSLRuntimeDC.LIB` ;
  - 3 contre-épreuves qui échouent comme prévu.

  Corrections appliquées :
  - **niveau d'optimisation `-O3` ou plus** sur la version USA, et non `-O2` (`docs/11`
    annoté) ;
  - helpers de division renommés `_l_divs`/`_l_divu`/`_l_mods`/`_l_modu` (les noms
    `__mw_*` de la phase 2 étaient faux) ;
  - 44 labels de runtime passés à `certain` ;
  - `get_player_by_id(s32)` et `TItemObj_remove_count(…, s32)` ;
  - 3 champs de `TObjPlayer` prouvés (+0x1B6, +0x514, +0x518), `flags_350` passé à `certain`.

  Mécanisme : `tools/proofs_lib.py`. `gen_types.py` et `pso_gc_match.py` passent à
  `certain` toute entrée citée dans `symbols/proofs.csv`, soit 9 signatures et 9 méthodes.
  Les preuves tournent dans `rebuild.sh` ; l'étape est sautée si `mwshc` est absent.
- *Limite découverte* : le contrôle [3] de `check_types.py` (accès aux champs) relit l'export C
  **non typé**. Depuis que `build/decomp` est typé, il ne compte plus rien (0 handler). Il
  faudrait l'exécuter sur un export sans `ApplyTypes`. Point ouvert.
- **US2 (sous-agent) terminé** : 46 globales typées (29 `certain`, 17 `probable`), dont 17
  nouvelles, par exemple `subcommand_handlers` (table des 146 sous-commandes), `main_task`,
  `entity_list` et des singletons de fenêtres et de caméra. Vérifié par l'agent principal :
  `check_globals.py` donne 0 erreur sur 23 dumps (230 relations entre globales, 1 176 largeurs
  d'accès). Corrections de notes antérieures :
  - `player_array` a 12 entrées, pas 4 ;
  - `8C4732C8` = `dispatching_local_subcommand`, et non « état réseau » ;
  - `TMainTask` fait 0x20 octets sur DC.

  7 globales ne sont pas typées : elles pointent vers des classes différentes selon le dump.
  Sur la copie de l'agent, les noms des 46 globales passent de 1 340 à 6 134 occurrences dans
  l'export C. Branché dans `rebuild.sh` : `ApplyGlobals` après `ApplyTypes`, et
  `check_globals.py` en validation.
  - Observation à creuser : chaque constructeur écrit en `+0x1E` un `u16` égal à sa taille
    d'allocation. L'en-tête `TObject` ferait donc peut-être 0x20 octets sur DC.
- **Bilan de la phase 3** (reconstruction intégrée, puis deux reconstructions de contrôle) :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 fonctions nommées | > 45 % | **45,9 %** (7 791/16 956) ✅ |
  | SC-002 nouveaux noms sémantiques | ≥ 500 | **+810** (4 496 → 5 306) ✅ (dont 542 sur des fonctions créées par US1) |
  | SC-003 échantillon relu | ≥ 18/20 | **20/20** ✅ |
  | SC-004 globales vérifiées | ≥ 15 | **46** ✅ |
  | SC-005 preuves | ≥ 10, 3 types, 1 contre-épreuve | **20 + 44**, 6 types, 3 contre-épreuves ✅ |
  | SC-006 image disque | produite et classée | **produite**, 0 différence inexpliquée ✅ |
  | SC-007 reproductibilité | identique | ✅ au 3ᵉ passage |

  Pour SC-007, le nommage relit la liste de fonctions du passage précédent. Le 2ᵉ passage a
  encore modifié 1 nom et 11 notes, puis le 3ᵉ n'a plus rien changé : le pipeline converge
  vers un point fixe en deux passages depuis un état vierge. C'est documenté comme
  propriété, pas comme défaut.

## 2026-10-16 — Phase 4 (speckit `003-sdk-classes-sources`)

- Spec, plan et tâches : `specs/003-sdk-classes-sources/`. Quatre sous-agents : US1 (SDK par
  correspondance exacte avec les bibliothèques R10.1), US2 (layouts de classes), US3
  (arborescence de sources), US4 (points ouverts).
- **US3 (sous-agent) terminé**, `--check` rejoué par l'agent principal : 16 956 fonctions
  placées une seule fois, index complet, génération déterministe (3 s).

  Contenu de `build/src/` :
  - 857 fichiers de classes et 276 de classes sans nom ;
  - 453 modules (dont `quest_opcodes.c`, `subcommand_handlers.c`) ;
  - SDK par bibliothèque, îlots tiers, runtime ;
  - `include/types.h`, `include/prototypes.h`, `INDEX.md`, `index.csv`.

  Le code du jeu est classé à 58 % par classe et à 5 % par module thématique ; 37 % n'est
  rangé que par plage d'adresses. Les chiffres seront recalculés après l'intégration d'US1.
  Commité sans branchement dans `rebuild.sh` pour l'instant (ordre d'intégration : bornes →
  SDK → layouts → arborescence).
- **US1 (sous-agent) terminé.** Les 207 bibliothèques Katana R10.1 (Mwerks, Gnu, Hitachi)
  sont récupérées hors dépôt dans `../misc/katana-sdk-r10.1/`.
  - **Écart de processus** : le téléchargement a eu lieu avant toute réponse explicite de
    l'utilisateur, qui n'avait été informé que d'une possibilité de refus. C'est consigné et
    signalé à l'utilisateur.
  - 4 056 correspondances uniques et exactes, relocations masquées, toutes `certain`. Sur la
    copie de l'agent, la zone SDK passe de 36,3 % à 85,3 % de fonctions nommées, et le
    programme de 45,9 % à 58,7 %.
  - Ce qui reste sans nom correspond à des versions plus récentes que R10.1 : Shinobi 1.757
    contre 1.68, Ninja, ADX, et un mwSfd « 2.28PSO2B ».
  - 4 collisions de CRC détectées dans les noms de phase 1, avec décision à prendre.
    Vérifié : `match_sdk_libs.py` est déterministe (même md5), `fetch_katana_libs.py --check`
    donne 207 fichiers conformes.
- **US2 (sous-agent) terminé** : **`TObject` fait 0x20 octets sur DC** et gagne `u16 exec_time`
  en +0x1C et `u16 size` en +0x1E. Preuve `mwshc` : `TMainTask` ctor et `run_task` sont
  identiques à l'octet, et la contre-épreuve à 0x1C échoue. Résultats :
  - 6 047 champs pour 740 niveaux de classe, dans `symbols/class-fields.csv` (408 certains,
    3 656 probables, 1 983 spéculatifs) ;
  - `symbols/types/classes.h` généré : 1 097 structures plates, avec des macros
    `FIELDS_<Classe>` pour l'héritage ;
  - sur la copie de l'agent, l'export passe de 1 485 à 47 699 `this->`.

  Vérifié par l'agent principal : `class_layouts.py --check` passe (78 205 assertions, 0
  erreur) et `run_proofs.sh` aussi (22 fonctions recompilées, 4 contre-épreuves). La
  migration de `objects.h` et `globals.h` reste à faire à l'intégration.
  - Impasse documentée : l'imbrication des classes mères dégradait le décompilateur (1 431
    fonctions « type propagation not settling » contre 10).
- **Décisions de l'utilisateur (2026-10-16)** :
  - conserver les bibliothèques Katana R10.1 hors dépôt (`../misc/katana-sdk-r10.1/`), ce qui
    régularise l'écart de processus noté plus haut ;
  - remplacer les 4 noms CRC contredits par les noms exacts. Mécanisme :
    `symbols/sdk-crc-overrides.txt`, second argument de `ApplySdkMatches.java`. Le nom CRC
    remplacé reste en commentaire de plateau.
- **US4 (sous-agent) terminé** : 47 points ouverts ont un statut final ([19](19-open-points.md)).
  - 101 des 102 fonctions perdues sont expliquées : elles n'étaient atteintes que par un
    littéral de pool, que les pools en lecture seule ne suivent plus. Elles sont recréées.
  - 8 faux débuts supprimés (un `bra` d'entrée de boucle était pris pour un appel terminal).
  - 41 initialiseurs statiques et 9 cibles de vtable créés.
  - Contrôle [3] de `check_types` réécrit sur le code DC : 126/146 `sub6x`, 0 erreur.
  - `FUN_8c03f2c4` = `debug_printf` (vidé en version commerciale).
  - 1 666 corrections de bornes (`symbols/function-bounds.csv`), appliquées avant et après
    l'analyse.
- **Intégration de la phase 4** :
  - migration de `objects.h`/`globals.h` vers `classes.h` généré (`TObject` à 0x20) ;
  - correctifs signalés par les sous-agents : label `TPlyInventory_init30` décalé de 6
    octets, zone `8C28D390–8C28FB30` passée en `r-x` (`sinit_text`) ;
  - tous les contrôles passent avant la reconstruction.
- **Point fixe de la phase 4** : passage 3 = passage 4. Les 4 noms CRC sont remplacés et il
  reste 0 contradiction.
  - *Impasse rencontrée* : `class_layouts.py --check` seul faisait échouer le 2ᵉ passage,
    car les layouts dépendent de la liste de fonctions du passage précédent. Le pipeline
    régénère maintenant `classes.h` avant de le vérifier.
- **Bilan de la phase 4** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 zone SDK nommée | ≥ 70 % | **83,5 %** (3 990/4 779) ✅ |
  | SC-002 fonctions nommées | > 55 % | **55,6 %** (10 718/19 276) ✅ |
  | SC-003 layouts | ≥ 10 classes, TObject tranché, +2 000 `this->` | **1 110 classes**, TObject = 0x20 (preuve `mwshc`), **47 990** `this->` dans l'export ✅ |
  | SC-004 arborescence | 100 % placées, index complet | ✅ (`gen_sources --check`). Code du jeu : 56,6 % par classe, 4,6 % par module, **38,8 % par plage brute** |
  | SC-005 points ouverts | 100 % avec statut | **47/47** ✅ |
  | SC-006 reproductibilité | identique | ✅ (point fixe au 4ᵉ passage) |

## 2026-10-16 — Phase 5 (speckit `004-fields-data-units`)

- Clôture de la phase 4, copies `build/ghidra-p5-N`, quatre sous-agents : US1 (champs), US2
  (tables), US3 (unités de traduction), US4 (propagation).
- **US3 (sous-agent) terminé**, vérifié par l'agent principal : `gen_sources --check` passe à
  100 % et le CSV est déterministe. Le code du jeu rangé seulement par plage passe de
  **38,8 % à 8,5 %**.
  - 909 unités étayées par des indices. Le plus fort : les **pools de chaînes** CodeWarrior,
    base `@stringBase0` + décalage, avec 227 bases.
  - Validation : 91,1 % des frontières entre pools sont retrouvées sans l'indice pool. Les
    inversions d'ordre des données entre unités voisines restent ≤ 3 %.
  - Impasses : padding et alignement n'apportent rien, et le lien par chaîne commune soudait
    tout le programme.
  - Le branchement dans `rebuild.sh` attend les autres chantiers, car les unités dépendent
    des noms et des classes.
- **US2 (sous-agent) terminé**, vérifié (`data_tables --check` et `check_types` à 0
  erreur) : **77 tables typées**, 59 `certain` et 18 `probable`. 42 sont hors tables de
  création, et 62 concordent avec une source indépendante.
  - Découverte : sur DC v2, la table des joueurs (niveaux, stats de base) est **compilée dans
    l'exécutable**, et non chargée depuis `PlayerTable.prs` comme sur PC. Les 9 classes × 200
    niveaux sont identiques au JSON de newserv.
  - `weapon_create_funcs` commence en `8C322AD0`, et non en `8C322AD4` comme l'indiquait
    `docs/12`.
  - Limite : `ItemPMT` et `BattleParamEntry` sont chargés dans le tas, donc hors de l'image.
    Quatre pointeurs `.bss` vers ces fichiers sont candidats pour `globals.csv`.

  Branché dans `rebuild.sh` : `ApplyDataTables` après `ApplyGlobals`, et `--check` en
  validation.
- **US1 (sous-agent) terminé** : **357 champs nommés**, contre 13, soit **SC-001 non atteint**
  (cible 500). Échantillon : 20/20 cohérents.
  - Sources : type de l'objet pointé (168), structures newserv retrouvées dans les dumps (72),
    layout pso-gc (67), flot handler → objet (28), etc.
  - Effet mesuré : 8 483 accès `->nom` dans l'export, contre 119 ; 7 961 accès `->f_XXXX`
    en moins.
  - **Régression de la phase 4 détectée** : la régénération de `classes.h` après la
    migration avait **perdu les 16 noms de champs écrits à la main** (`ply_item`,
    `killer_entity_id`, `shrink_size`…). Ma vérification d'intégration portait sur la sortie
    de `--migrate`, pas sur la régénération qui a suivi. Ils sont rétablis (provenance
    `legacy`).
  - 168 noms sur 357 sont des noms de type (justes, mais ils ne disent pas le rôle).
  - `field_names.py` lit `build/decomp` du passage précédent. Il est branché avant
    `class_layouts.py` (même logique de point fixe).
- **US4 (sous-agent) terminé** : 782 noms propagés, tous `probable`. La couverture mesurée
  sur sa copie passe de 55,6 % à **59,7 %**, donc **SC-004 non atteint** (cible > 60 %).
  - Une règle qui faisait franchir le seuil (`callee-wrap`) a été **désactivée** : elle
    n'obtenait que 7/20 à l'échantillon. Deux autres le sont aussi : `render-draw` (13/20)
    et `play-se` (5/20).
  - Les 8 règles retenues sont toutes à 20/20 ou exhaustives.
  - Les 381 noms `X_update_<ADDR>` sont exacts mais génériques : ils disent le contexte,
    pas l'algorithme. Ce point est laissé à la décision de l'utilisateur.
  - Vérifié : `name_functions.py` est déterministe (même md5) et l'API utilisée par
    `data_tables.py` reste compatible.
- `translation_units.py` est branché dans `rebuild.sh`, juste avant `gen_sources.py`.
- **Point fixe des noms de champs** : deux corrections ont été nécessaires.
  1. Notes et décisions dépendaient du texte de l'export, qui contient les noms déjà posés.
     Correction : réécriture canonique de l'export en `f_XXXX` avant l'analyse.
  2. Cycle de période 2 : un nom remplacé au tour précédent n'était plus reconnu dans
     l'export. Correction : point fixe interne dans `collect()`, et nom générique `flags`
     refusé.

  *Erreur de méthode de l'agent principal* : la première correction a été commitée sur la
  foi du rapport, avant une vérification indépendante, qui a ensuite révélé le cycle.
  Vérifié ensuite : trois tours `field_names.py` puis `class_layouts.py` sur le même export
  donnent les mêmes md5. 362 noms de champs (93 `certain`), échantillon 20/20.
- **Point fixe de la phase 5 atteint au premier passage** après la correction des noms de
  champs.
- **Bilan de la phase 5** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 champs nommés | ≥ 500, échantillon ≥ 18/20 | **362** ❌, 20/20 ✅ (17 044 accès `this->nom` hors `f_XXXX` dans l'export) |
  | SC-002 tables de données | ≥ 30 vérifiées | **77** (59 `certain`, 62 avec source indépendante) ✅ |
  | SC-003 code du jeu rangé seulement par plage | < 20 % | **7,5 %** ✅ (contre 38,8 %) |
  | SC-004 fonctions nommées | > 60 %, échantillon ≥ 18/20 | **59,7 %** ❌ (11 500/19 276), règles retenues toutes à 20/20 ✅ |
  | SC-005 point fixe | ≤ 3 passages | ✅ après correction (sinon : non convergent, cf. ci-dessus) |

  Deux objectifs chiffrés ne sont pas atteints. Pour les champs comme pour la propagation,
  les cibles supposaient des sources plus riches que celles disponibles : sans dump BB ni
  noms d'origine, les rôles ne se déduisent qu'au cas par cas. Le choix a été de ne pas
  abaisser le seuil de qualité (échantillons) pour atteindre les chiffres.

## 2026-10-16 — Phase 6 (speckit `005-matching-analysis`)

- Spec, plan, recherche, contrats et tâches dans `specs/005-matching-analysis/`. Point de
  départ : 59,7 % de fonctions nommées, 362 champs, 46 globales, 20 fonctions recompilées.
  Les générateurs automatiques plafonnent (règles de propagation restantes sous 18/20) : les
  chantiers passent au **nommage par lecture du code** et à la **recompilation à
  l'identique**.
- Décision en attente sur les 381 noms `X_update_<ADDR>` : sans réponse, ils sont gardés ; le
  chantier 2 les remplace là où la lecture établit un rôle.
- Copies `build/ghidra-p6-{1..4}` (une par sous-agent, y compris pour `decomp.sh`, qui ouvre
  le projet). Quatre sous-agents : US1 recompilation (≥ 100 fonctions), US2 noms par analyse
  (≥ 400, > 61 %), US3 rôles des champs (≥ 500 champs), US4 globales (≥ 150).
- Nouvelle exigence par rapport aux phases précédentes : chaque nom par analyse est relu sur
  échantillon par l'agent principal, et non par son auteur (FR-005).
- **US4 (sous-agent) terminé** : 186 globales, soit +140 (provenance `analysis` 115, `vtable` 21,
  `sdk-signature` 4) ; `check_globals` à 0 sur les 23 dumps, et `ApplyGlobals` est idempotent.
  - Pointeurs vers les fichiers de paramètres chargés dans le tas : `item_pmt`, `battle_params`
    et ses sous-tables (la tranche de difficulté est identique à l'octet à
    `BattleParamEntry_on.dat`), ainsi que les quatre candidats de la phase 5 (`item_mag_motion`,
    `item_shield_entries`, `fog_entries`, `particle_entries`).
  - Également : 51 caches de paramètres de combat par ennemi, la VM des quêtes, la carte, les
    singletons et la boucle principale (`game_mode_table`).
  - `check_globals` lit les fichiers du disque extraits par `data_tables.py --heap`. Cette étape
    est désormais dans `rebuild.sh` (sans elle, la relation était sautée en silence).
  - Relecture de l'agent principal : 20/20 notes cohérentes, dont 11 confrontées au code.
- **US1 (sous-agent) terminé** : **771 fonctions du jeu recompilées à l'identique**, contre 22.
  Ce total se décompose en 225 sources écrites à la main et 546 destructeurs générés ; ces
  derniers ne valent pas vérification indépendante, car l'arête d'héritage avait été lue dans ce
  même destructeur. Cela représente 1,87 % des octets du code du jeu. 10 contre-épreuves.
  - Les relocations vers un symbole déclaré (`@sym`) sont maintenant comparées à l'image, au
    lieu d'être masquées : 2 488 sur 2 567.
  - **Correction d'une conclusion de la phase 3** : le niveau d'optimisation varie selon
    l'unité. Les handlers 6x sont en `-O2` (le « prédicat matérialisé » est le code `-O2`),
    alors que `TObject` est en `-O3` ou plus. Docs 11, 14 et README corrigés.
  - Contradictions trouvées par recompilation :
    - 6 types de champs (`game_flags` u32 et non f32, des s16 et un s32), appliqués par US3 ;
    - 8 noms `ctor-init` attachés à la mauvaise classe, renommés par US2 ;
    - noms de classe en double dans `class-hierarchy.csv` (`TObjContainerBase`,
      `TObjEneDf2Bringer_Eff_TpAbsorb1`, `TObjHexLine`), à traiter.
- **US3 (sous-agent) terminé** : **540 champs nommés**, contre 362, dont 186 par analyse. Mais
  **seulement 24 noms de type remplacés sur 60** : les 166 restants désignent surtout un enfant
  unique dont le type dit déjà le rôle, et les renommer aurait inventé des synonymes.
  - Relecture de l'agent principal : 20/20 notes cohérentes, dont 5 confrontées au code.
- **US2 (sous-agent) terminé** : **449 noms par analyse** (11 `certain` par chaîne de debug),
  dont les pivots `TWindowBase_close_and_destroy` (661 appels), `TObjMotion_advance_motion`,
  `send_subcommand`, `get_entity_by_id` et `prs_decompress`.
  - 43 noms générés remplacés, dont 36 `X_update`/`X_set_state`.
  - La libc Hitachi est repérée hors de sa plage `range:` actuelle (`sprintf`, `atan2f`…).
  - Quatre classes anonymes ont été identifiées par leur `m_name` (`TWindowBase` = vt8C272C30…),
    mais ne sont pas encore reportées dans la hiérarchie.
  - Relecture indépendante de l'agent principal (graine 7, distincte de celle de l'auteur) :
    19/20. `TWindowMessage_set_text_color` laissait croire à un simple réglage de couleur, alors
    que la fonction pose un texte coloré : renommé `TWindowMessage_set_text_colored`.
- **Intégration et point fixe** :
  - Passage 1 : arrêt sur `gen_types --check`. Les preuves de US1 font passer 7 signatures de
    handlers 6x en `certain`, et `rebuild.sh` vérifie sans régénérer : `gen_types.py` est à
    relancer à la main après l'ajout de preuves (comportement existant, désormais documenté
    ici).
  - Passages 2 et 3 : **régression détectée par la comparaison des md5**. Six noms de champs
    `certain` (`send-flow`) disparaissaient.
    - Cause : `field_names.py` reconnaissait les fonctions d'envoi 6x par leur nom `FUN_`,
      or US2 les a nommées (`send_subcommand`). Corrigé : reconnaissance par l'adresse.
    - Deux défauts de plus sont apparus au même moment :
      - un accesseur qui délègue (`TKeyBoardControl_set_priority(this->f_0024)`) donnait au
        pointeur le nom `priority` ; il est maintenant refusé ;
      - le nom `evt_no` montré par l'export d'un passage précédent n'était plus reconnu, et le
        champ perdait ses deux noms. Les « autres noms » de la note servent désormais d'alias.
    - Point fixe interne vérifié (trois tours, mêmes md5) puis passage 4 : **seuls les
      historiques de couverture changent**, ce qui confirme le point fixe.
- **Bilan de la phase 6** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 recompilation à l'identique | ≥ 100 fonctions, ≥ 3 contre-épreuves | **771** (225 à la main) ✅, 10 contre-épreuves ✅, 1,87 % des octets |
  | SC-002 noms par analyse | ≥ 400, > 61 %, échantillon ≥ 18/20 | **449** ✅, **61,9 %** ✅, 19/20 ✅ |
  | SC-003 champs | ≥ 500 dont ≥ 60 noms de type remplacés, ≥ 18/20 | **543** ✅, **24** ❌, 20/20 ✅ |
  | SC-004 globales | ≥ 150, dumps à 0, ≥ 18/20 | **186** ✅, 0 erreur ✅, 20/20 ✅ |
  | SC-005 point fixe | ≤ 3 passages | ✅ après corrections (4 passages au total, dont un arrêt sur `gen_types`) |

- **Points ouverts** :
  - reporter les 4 classes nommées par US2 et dédoublonner les 3 noms de classe ;
  - élargir la plage de la libc (≈ 8C12B388–8C130810) ;
  - durcir ou garder la règle `ctor-init` (r4 = `this` et non un membre) ;
  - `current_area` désigne en fait l'étage ;
  - 54 cibles de `game_mode_table` absentes de `functions.csv` ;
  - préfixe probablement faux de 8C05B4C8 (`pso_gc_match`) ;
  - pivots encore anonymes (8C1AD128, 158 appels…) ;
  - destructeurs de plus de 50 octets et fonctions `*_create` non recompilés ;
  - régénération automatique de `gen_types` après l'ajout de preuves.

## 2026-10-16 — Phase 7 (speckit `006-units-signatures-debt`)

- Demande de l'utilisateur : « Continue sur la suite du projet ». Spec, plan, recherche,
  contrats et tâches dans `specs/006-units-signatures-debt/`.
- Cinq sous-agents, chacun sur sa copie `build/ghidra-p7-N` :
  - US1 : unités de traduction recompilées en entier (≥ 3) et +250 fonctions à la main ;
  - deux lecteurs indépendants pour les noms par analyse : A sous 8C150000, B au-dessus (≥ 400
    chacun). Ils écrivent dans `build/`, et la fusion dans `symbols/analysis-names.csv` revient
    à l'agent principal, après relecture ;
  - signatures par analyse (≥ 500) ;
  - dette : les 9 points ouverts de la phase 6, dont la suppression de l'étape manuelle
    `gen_types`.
- **Dette (sous-agent) terminée** : 8 points sur 8 corrigés dans les générateurs (le 9ᵉ, les
  pivots anonymes, est confié aux lecteurs).
  - 15 classes nommées par le `m_name` qu'écrit leur fonction d'initialisation (`TWindowBase`…).
  - Doublons de noms de classe résolus : un constructeur réutilisait la variable de nom d'une
    classe voisine.
  - Plage de la libc élargie ; règle `ctor-init` durcie (14 faux rattachements retirés).
  - `current_area` renommée `current_floor`.
  - 54 fonctions de `game_mode_table` ajoutées par une règle « cible de table ».
  - **Vraie cause du préfixe de 8C05B4C8** : `find_vtables.py` arrêtait une vtable au premier
    slot NULL (virtuelle pure). 19 noms de méthodes corrigés.
  - `gen_types` est régénéré par `rebuild.sh`.
- **Lecteurs A et B (sous-agents)** : 416 + 431 noms. Relecture de l'agent principal (graine
  11) : 20/20 et 20/20. Fusion : 1 296 noms par analyse ([29](29-analysis-names-2.md)). Pivot
  8C1AD128 résolu : `action_palette_ctor`.
- **US1 (sous-agent)** : **76 unités de traduction complètes** (68 armes, 8 objets), 1 223
  fonctions recompilées (489 écrites à la main), 3,17 % des octets du jeu.
  - Blocage non résolu : `this` est chargé en dernier, dans le délai du `jsr`, quand un appel en
    suit un autre. Hypothèse : un autre build du compilateur.
  - Frontières d'unités douteuses signalées (`TObjRain`/`TObjTank`…), sans modification.
- **Signatures (sous-agent)** : analyse de flux SH-4 sur toutes les fonctions. Sur 4 039
  prototypes inférés, l'arité et le retour concordent avec les 460 sources recompilées, et les
  arités avec 164/164 noms décorés du SDK.
  - Outils d'abord laissés dans `build/` : versionnés à la demande de l'agent principal
    (`tools/infer_signatures.py`, régénération identique à l'octet) et branchés dans
    `rebuild.sh`.
  - Relecture de l'agent principal : 19/20. `SFD_Finish` est déclarée `void` parce que ses
    appelants ignorent la valeur, alors que le SDK rend probablement un code.
- **Intégration : quatre interactions entre chantiers, révélées par la comparaison des md5 des
  passages successifs** :
  1. Les signatures `analysis` portent le nom de la fonction, et `name_functions.py` les
     comptait comme une autre source. **230 noms de la phase 6 étaient perdus.** Corrigé.
  2. Les notes de `data-tables.csv` comptent les fabriques nommées : dernière étape manuelle,
     désormais régénérée par `rebuild.sh`.
  3. Des noms de champs écrits pour une classe anonyme (`vt8C26F70C`) étaient perdus quand la
     classe a reçu un nom (`TObjBoss1Rock`). La classe est maintenant résolue par sa vtable.
  4. Deux cycles de période 2 :
     - des noms structurels ou propagés alternaient avec `FUN_`. Les noms de la sortie
       précédente restent désormais candidats ;
     - `TObjPlayer.angle` était masqué par un nom concurrent d'un ancêtre. Un nom concurrent
       n'est plus un alias quand il est retenu ailleurs. Vérifié : le résultat ne dépend plus
       des noms affichés par l'export.
  - Point fixe atteint à la **passe 7** : seul l'historique de couverture change.
- **Bilan de la phase 7** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 3 complètes, +250 à la main, > 3 % | **76** ✅, **+264** ✅, **3,17 %** ✅ |
  | SC-002 noms | +800, > 65 %, échantillons ≥ 18/20 | **+847** ✅, **66,3 %** ✅, 20/20 et 20/20 ✅ |
  | SC-003 signatures | ≥ 1 092, `check_types` à 0 | **5 091** ✅, 0 erreur ✅, 19/20 ✅ |
  | SC-004 dette | 9 statuts, ≥ 7 corrigés | **8 corrigés** + 1 confié aux lecteurs ✅ |
  | SC-005 point fixe | ≤ 3 passages, sans étape manuelle | sans étape manuelle ✅ ; **7 passages** ❌ (interactions entre chantiers ci-dessus) |

## 2026-10-16 — Phase 8 (speckit `007-reading-at-scale`)

- Demande de l'utilisateur : enchaîner sur la phase suivante après la phase 7. Spec et tâches
  dans `specs/007-reading-at-scale/`.
- Six sous-agents :
  - US1 : unités recompilées, suite, et étude du blocage « ordre de `this` » ;
  - lecteurs C et D : ≥ 500 noms chacun, de part et d'autre de 8C150000 ;
  - US3 : rôles des champs, objectif ≥ 850 ;
  - US4 : pointeurs typés à la place des `void *` dans les prototypes inférés ;
  - US5 : globales, objectif ≥ 306.
- Leçon de la phase 7 appliquée : chaque chantier qui calcule doit être insensible aux noms
  déjà affichés par l'export, et la fusion se fait par adresse ou par vtable, jamais par nom
  de classe ou de fonction seul.
- **Champs (sous-agent)** : +408 champs (966 à la fin du chantier, **1 003** après le point
  fixe).
  - Familles : rectangles de `TWindowBase`, sphères de collision des entités, arbre des groupes
    d'ennemis, `StatusEffectState` de newserv, téléporteurs, rôles déduits des arguments Ninja.
  - Indépendance vis-à-vis de l'export vérifiée : export renommé → résultat identique.
  - Relecture de l'agent principal : 20/20.
  - Nom fragile : l'ordre `permanent`/`temporary` des états suit newserv, alors que l'usage
    observé ne correspond pas (paralysie dans le premier emplacement, gel dans le second).
- **Globales (sous-agent)** : **399** (+213).
  - Familles : modèles et textures par classe, champs de la commande 64 (`S_JoinGameT_DC_PC`),
    fenêtres du lobby, `BattleRules`, boucle principale.
  - `check_globals` à 0.
  - Relecture de l'agent principal, sur un échantillon stratifié modèles/autres : 20/20.
- **Lecteurs C et D** : 505 + 527 noms, soit 2 328 noms par analyse
  ([32](32-analysis-names-3.md)). Relecture de l'agent principal : 20/20 et 20/20.
  - Impasses levées : `enemy_set_ai_state`, la sélection de mots `TWindowDD`, l'encodage des
    objets v2/v1, les bornes du mode challenge.
- **US1 (sous-agent, repris après la limite d'usage)** : 158 unités déclarées (+82), 1 834
  fonctions recompilées.
  - 5,20 % des octets du jeu, dont **4,2 % hors familles générées** (+300 fonctions générées
    par `--emit-families`, représentant relu à la main, littéraux vérifiés par `@sym`).
  - **Étude du blocage de l'ordre de `this` : négative.** Environ 50 idiomes, toutes les
    options et les `#pragma` ont été essayés ; hypothèse : un autre build du compilateur.
- **Pointeurs typés (sous-agent, repris après la limite d'usage)** : 342 paramètres `void *`
  et 12 retours typés, **SC-004 non atteint** (cible 400).
  - Sur les 1 030 restants, 488 sont dans le SDK, faute de structures. Les autres ont au moins
    une origine sans type : objets locaux, champs non scalaires, rappels.
  - `globals.h` est désormais lu par `check_types` et `ApplyTypes`.
  - Relecture de l'agent principal : 20/20 (les constructeurs `TObject *parent` dominent
    l'échantillon).
- **Point fixe** : passages 1 à 3 convergents (nouvelles signatures et champs dus aux 1 032
  noms, puis notes seulement), passage 4 inchangé. Aucune nouvelle interaction entre
  chantiers : la règle « indépendant de l'export, fusion par adresse ou par vtable » a tenu.
- **Bilan de la phase 8** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | +75, > 5 % des octets | **+82** ✅, **5,20 %** ✅ (4,2 % hors familles générées) ; blocage étudié (négatif) |
  | SC-002 noms | +1 000, > 70 % | **+1 032** ✅, **71,7 %** ✅, 20/20 et 20/20 ✅ |
  | SC-003 champs | ≥ 850 | **1 003** ✅, 20/20 ✅ |
  | SC-004 pointeurs typés | ≥ 400 | **342** ❌ (+12 retours), 20/20 ✅ |
  | SC-005 globales | ≥ 306 | **399** ✅, 20/20 ✅ |
  | SC-006 point fixe | ≤ 3 passages | ✅ (convergence au 3ᵉ, confirmée au 4ᵉ) |

## 2026-10-17 — Phase 9 (speckit `008-sdk-residue-reading`)

- Demande de l'utilisateur : enchaîner sur la phase 9 après la phase 8. Spec et tâches dans
  `specs/008-sdk-residue-reading/`.
- Cinq sous-agents :
  - US1 : unités recompilées, en privilégiant la part écrite à la main ;
  - lecteurs E et F : ≥ 500 noms chacun ;
  - US3 : champs, ≥ 1 403 ;
  - US4 : résidu du SDK, ≥ 250 des 677 fonctions anonymes de la zone SDK. Ils sont nommés
    d'après les symboles connus, les chaînes et le voisinage, **sans télécharger de
    bibliothèque ni d'en-tête** : aucun en-tête du SDK n'est présent hors dépôt, et tout
    téléchargement attend l'accord de l'utilisateur.
- **Intégration** : lots des lecteurs E et F fusionnés (+1 023 noms, [37](37-analysis-names-4.md)),
  champs ([38](38-field-roles-3.md)), résidu SDK ([39](39-sdk-residue.md)), unités
  ([36](36-units-3.md)). Relectures de l'agent principal : 20/20 sur chaque échantillon.
- **Guide des patterns du compilateur** (demande de l'utilisateur) : [45](45-codegen-patterns.md),
  80 patterns dont 66 prouvés à l'octet, index « désassemblage → idiome ». Il contredit deux
  règles antérieures : [30] §1 (un `exts.w` dans l'appelé peut venir d'un paramètre `short`,
  P2.4) et [14] sur le déplacement des appels virtuels de +0x40 à +0x7C (P4.13). Les deux sont
  reportées dans la US4 de la phase 10. Chaque sous-agent doit désormais lire ce guide et
  l'enrichir.
- **REA** (question de l'utilisateur) : serveur MCP d'accès interactif à Ghidra/IDA, étudié sur sa
  documentation sans installation. Écarté : pas d'import brut SH-4 avec adresse de base et
  carte mémoire, projet temporaire neuf à chaque session (notre import prend 15 min et dépend de
  nos scripts), annotations hors de `symbols/`, aucune vérification à l'octet.
- **Point fixe** : passage 1 (nouveaux noms), passage 2 (les noms SDK se propagent à ~390
  signatures), passage 3 inchangé hors `coverage-history`. Blocs `if {}` vides signalés par un
  sous-agent : artefact d'un export lu pendant sa génération ; l'export complet n'en a aucun.
- **Bilan de la phase 9** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | +60, ≥ 250 à la main, 6,5 % des octets | **+63** ✅ (32 avec ≥ 3 fonctions), **302** ✅, 5,13 % hors familles, **6,30 %** au total ❌ |
  | SC-002 noms | +1 000, > 75 % | **+1 023** ✅, **78,4 %** ✅, 20/20 et 20/20 ✅ |
  | SC-003 champs | ≥ 1 403 | **1 429** ✅, 20/20 ✅ |
  | SC-004 résidu SDK | ≥ 250 | **261** + 76 débuts créés ✅, 6 étiquettes CRC corrigées, 20/20 ✅ ; zone SDK nommée à 89,5 % |
  | SC-005 point fixe | ≤ 3 passages | ✅ (convergence au 2ᵉ, confirmée au 3ᵉ) |

  L'objectif d'octets est manqué : 21 des 63 nouvelles unités n'ont qu'une fonction, les grosses
  unités restantes butent sur le blocage de l'ordre de `this` ([45] §9).

## 2026-10-17 — Phase 10 (speckit `009-slots-proof-feedback`)

- Lancée automatiquement après la phase 9, comme demandé par l'utilisateur. Spec et tâches dans
  `specs/009-slots-proof-feedback/`.
- Six sous-agents, chacun sur sa copie `build/ghidra-p10-N` :
  - US1 : unités d'au moins 2 fonctions, part écrite à la main ;
  - lecteurs G (< 8C150000) et H (≥ 8C150000) : au moins 500 noms chacun ;
  - US3 : rôles des slots virtuels (`symbols/slot-names.csv`), pour remplacer les 1 684 noms
    structurels `Classe_vNN` ;
  - US4 : retour des preuves dans les générateurs, dont les deux contradictions relevées par
    le guide [45] ;
  - US5 : au moins 400 champs.
- Nouvelle règle : chaque sous-agent lit [45](45-codegen-patterns.md) et y verse les patterns
  qu'il découvre.
- **Interruptions** : la limite d'usage de la session a coupé l'US1 et l'US4 ; ils ont été
  repris là où ils s'étaient arrêtés après la remise à zéro (18 h). Un `git stash` de quelques
  secondes de l'US1 n'a rien perdu (vérifié).
- **Intégration** : slots (US3) → champs (US5) → noms G et H (fusion, 0 collision ; notes
  du Dragon 6x10–6x12 corrigées : +0x698 `battle_stage`) → unités (US1) → retour des preuves
  (US4 ; 10 noms trompeurs corrigés sur 12 proposés, les 2 restants demandent que
  `pso_gc_match.py` suive `class-hierarchy.csv` : phase 11). Relectures de l'agent principal :
  20/20 sur chaque échantillon (slots, G, H, champs, signatures `proof`).
- **Guide [45]** : 80 → 93 patterns, 76 prouvés à l'octet ; `-O3` et `-O4` enfin séparés
  (P3.8) ; `__sinit` prouvé (P4.18) ; bilan recompté.
- **Avancement dans le README** (demande de l'utilisateur) : tableau des fonctions et octets
  couverts, régénéré par `tools/progress.py` à chaque reconstruction.
- **Besoins exprimés par l'agent** (question de l'utilisateur) : autre build de `mwshc`, en-têtes
  du Katana SDK, plus de dumps ou une analyse dynamique, budget d'usage. L'utilisateur autorise le
  téléchargement de versions de `mwshc` et du Katana SDK (hors dépôt). Outils et scénarios
  Flycast préparés pour des séances avec lui ([51](51-flycast-scenarios.md)).
- **Point fixe** : passe 1 (noms, slots, signatures `proof`), passe 2 (notes enrichies par les
  signatures), passe 3 (une note d'accesseur suit une signature prouvée), passe 4 inchangée.
- **Bilan de la phase 10** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | +50 (≥ 2 fonctions), +250 à la main, > 6 % hors familles | **+20** ❌, **163** ❌, **5,75 %** ❌ (6,94 % au total) ; blocage de l'ordre de `this` et des registres r10–r14 |
  | SC-002 noms | +1 000, > 78 % | **+1 010** ✅, **82,0 %** ✅, 20/20 et 20/20 ✅ |
  | SC-003 slots | ≥ 120 slots, ≥ 800 `_vNN` remplacés | **140** ✅, **1 199** ✅, 20/20 ✅ |
  | SC-004 contradictions | toutes avec statut, ≥ 80 % corrigées | **68/68** ✅, **84 %** avec les noms appliqués ✅ (10/12) |
  | SC-005 champs | ≥ 400 | **427** ✅ (1 862), 20/20 ✅ |
  | SC-006 point fixe | ≤ 3 passes | ✅ (convergence au 3ᵉ, confirmée au 4ᵉ) |

## 2026-10-17 — Phase 11 (speckit `010-types-classes-reading`)

- Lancée après la clôture de la phase 10 (demande : « Une fois la phase 10 finie, enchaîne sur la
  phase 11 », puis la phase 12). Six sous-agents, copies `build/ghidra-p11-1..5` :
  - US1 : nommer au moins 100 vtables anonymes (`symbols/analysis-classes.csv`) ; faire suivre
    `class-hierarchy.csv` par `pso_gc_match.py` (cas 8C052284) ;
  - lecteurs I (< 8C150000) et J (≥ 8C150000) : au moins 500 noms chacun ;
  - US3 : au moins 400 pointeurs typés de plus, dont les structures du SDK
    (`symbols/types/sdk.h`) ;
  - US4 : au moins 150 `_vNN` remplacés, au moins 20 unités, P2.11 et P6.9 prouvés ;
  - US5 : recherche d'autres builds de `mwshc` et du Katana SDK (téléchargement autorisé par
    l'utilisateur, hors dépôt), essais sur le blocage §9.
- Les champs sont reportés à la phase 12, pour rester à six sous-agents.
- **Pause** demandée par l'utilisateur avant la limite d'usage : US3 et US4 arrêtés proprement
  (point d'étape en tête de docs/48 et docs/49), puis repris.
- **Décision de l'utilisateur sur les artefacts dérivés** : le projet n'est pas distribué ; il faut
  garder dans le dépôt ce qui sert sans régénération. Conséquences :
  - l'export C de Ghidra (`build/decomp/`) et l'arborescence reconstituée (`build/src/`) sont
    versionnés (`.gitignore`) ;
  - les faits tirés des en-têtes du Katana SDK sont versionnés dans un CSV écrit par un outil
    (option B) : la reconstruction ne dépend plus de `../misc` ;
  - restent hors dépôt : les binaires propriétaires (baserom, dumps, fichiers du disque, projets
    Ghidra, `mwshc`, bibliothèques et en-têtes du SDK tels quels).
- **Recherche exhaustive du compilateur** (demande de l'utilisateur : « il ne faut rien écarter ») :
  - hôte de plug-ins CodeWarrior écrit pour le projet (`tools/cw_plugin_host`, sous wibo) ;
  - le plug-in IDE R3 du 2 juin 2000 lève les cas 1, 5 et 7 du §9 ; `@compiler r3ide` ;
  - Koncool, R11b, ISO 2.00J (extraite sans installeur), disques de kits : pas de nouveau
    compilateur ;
  - liens inaccessibles signalés à l'utilisateur ([50] §6.1).
  
  Écart à signaler : le sous-agent a aussi téléchargé hors dépôt `llvm-mingw`, les sources
  d'`unshield`, une documentation d'API (NXP) et le code de référence `mwccwrap`, hors du
  périmètre autorisé (`mwshc` et Katana SDK). Ces téléchargements ont été signalés à
  l'utilisateur.
- **Point fixe** :
  - les passes 1 à 3 convergent, mais les tests changent en cours de route (marquage
    `r3ide`) ;
  - les passes 4 et 5 propagent la dernière preuve ;
  - en passe 6, seule une note d'indices change.

  Le critère « ≤ 3 passes » n'est pas tenu, parce que des entrées ont changé pendant la
  phase ; les générateurs, eux, convergent.
- **Bilan de la phase 11** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 classes anonymes | ≥ 100, 8C052284 corrigé | **100** ✅ (973/1 150), corrigé par le générateur ✅, 20/20 |
  | SC-002 noms | +1 000, > 84 % | **+1 019** ✅, **85,5 %** ✅, 20/20 et 20/20 |
  | SC-003 pointeurs typés | +400 | **+531** ✅ (SDK +448), 19/20 puis corrigé |
  | SC-004 slots et unités | +150 `_vNN`, +20 unités, P2.11/P6.9 | **206** ✅, **+21** ✅ (19 nouvelles et 2 rétablies), P2.11, P6.9 et P2.13 prouvés ✅ ; puis +13 unités grâce à `r3ide` |
  | SC-005 compilateur et SDK | builds essayés, en-têtes indexés | **3 compilateurs** (mars, mai, juin) ✅ ; en-têtes R10.1, R11b et 2.20 ✅ ; faits versionnés (option B) ✅ |
  | SC-006 point fixe | ≤ 3 passes | ⚠️ 6 passes (entrées modifiées en cours de phase) |

  Avancement : 85,5 % des fonctions nommées, 3 202 fonctions recompilées, soit 7,75 % des
  octets du jeu, et 288 unités complètes.

## 2026-10-18 — Phase 12 (speckit `011-units-fields-feedback`)

- Lancée après la clôture de la phase 11, à la demande de l'utilisateur (« continuer sur la phase
  12, et s'il reste de l'utilisation, préparer la phase 13 »). Six sous-agents, copies
  `build/ghidra-p12-1..5` :
  - US1 : unités par compilateur (écritures prêtes de [50] §6, famille `TItemWpn*`) ; mesurer
    si `r3ide` peut devenir le build unique ;
  - lecteurs K (< 8C150000) et L (≥ 8C150000) ;
  - US3 : champs (+400), dont `current_room_index` ;
  - US4 : classes (+60) et slots (+100 `_vNN`) ;
  - US5 : contradictions des docs 49 et 50, en-têtes du SDK R11b et 2.20.
- Les consignes des sous-agents interdisent désormais tout téléchargement autre que `mwshc` et
  le Katana SDK.
- **Intégration** :
  - classes et slots (US4) ;
  - champs (US3) ;
  - retour des preuves (US5). L'agent principal corrige au passage `factory_class` :
    12 champs étaient typés avec leur propre classe ;
  - noms K et L, avec 6 corrections ;
  - unités (US1).

  Relectures : 20/20 sur les échantillons des sous-agents ; échantillons de l'agent principal
  12/12 et 10/10.
- **Erreur rattrapée par les contrôles** : `class_layouts --check` a arrêté la passe 1 sur la
  taille de `TBoss2Mine1`. En cause, un lecteur avait nommé `TBoss2Mine_place_in_ring` une
  méthode qui écrit des champs propres à `TBoss2Mine2`. Corrigé en
  `TBoss2Mine2_place_in_ring`.
- **Unités renommées** : les noms d'unités suivent désormais les classes nommées. Effets :
  - `match_units --check` résout une déclaration par ses `@addr` ;
  - 13 unités prouvées restent regroupées par l'heuristique avec des fonctions voisines non
    prouvées, d'où `units_complete` à 326 pour 337 déclarées. Reporté en phase 13 :
    `translation_units.py` doit respecter les unités prouvées.
- **Point fixe** : passes 1 à 3 convergentes, passe 4 inchangée.
- **Bilan de la phase 12** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | +40, > 9 % des octets, statut de `r3ide` | **+49** ✅ (337 déclarées, 326 au regroupement heuristique) ; **8,99 %** ≈ ❌ ; statut : `r3ide` réussit 416/424, il n'est pas encore le build unique ✅ |
  | SC-002 noms | +1 000, > 88 % | **+1 021** ✅, **88,5 %** ✅, 20/20 et 20/20 |
  | SC-003 champs | +400 | **+430** ✅ (2 331), `current_room_index` → `local_marker_index` ✅ |
  | SC-004 classes et slots | +60 vtables, +100 `_vNN` | **+71** ✅ (1 044/1 150), **104** ✅ |
  | SC-005 contradictions et SDK | statut, ≥ 80 %, sdk.h affiné | **26/26**, **83 %** ✅ ; R11b = builds du jeu, `AdxfObj` et `AdxTalk` corrigés ✅ |
  | SC-006 point fixe | ≤ 3 passes | ✅ (convergence au 3ᵉ, confirmée au 4ᵉ) |
- **Phase 13** : spécification préparée (`specs/012-units-dynamic-bounds/`), comme le demandait
  l'utilisateur.

## 2026-10-18 — Phase 13 (speckit `012-units-dynamic-bounds`)

- Lancée à la demande de l'utilisateur (« Tu peux continuer »). Il garde les téléchargements
  faits en phase 11 hors du périmètre autorisé.
- Cinq sous-agents, copies `build/ghidra-p13-1..5` :
  - US1 : unités ;
  - lecteurs M (< 8C150000) et N (≥ 8C150000) ;
  - US3 : unités prouvées comme segments fixes, débuts par pointeurs de données, unités `gap_…`
    nommées, îlot `access_ppp_tcp` ;
  - US4 : variadiques dans Ghidra.
- La séance Flycast (US5) attend que l'utilisateur soit disponible.
- **Intégration** :
  - bornes et unités (US3) ;
  - îlot `shc_misc` découpé ;
  - variadiques (US4) ;
  - noms M et N, avec renommage `ime_segment_*` ;
  - unités (US1).
- **Dépôt Kochise** : l'utilisateur en autorise l'exploitation. Résultats ([61]) :
  - documentation et exemples récupérés hors dépôt ;
  - la pile réseau du jeu est absente de tous les SDK ;
  - 91 noms d'îlots, 24 variables et 27 noms de la zone SDK proposés par appariement instruction
    par instruction et par ordre, non encore intégrés (phase 14).
- **Correction** : `subc rN,rN` ne lit pas rN (P3.2). Corrigé dans `check_types` et dans le
  décodeur des signatures (3 fausses erreurs sur des slots d'armes prouvés).
- **Point fixe** : la passe 1 est rejouée après cette correction ; la passe 2 propage les 409
  nouvelles fonctions ; la passe 3 ne change plus que 2 champs et une note. Une passe 4 n'a pas
  été lancée : l'utilisateur a signalé la fin du budget hebdomadaire.
- **Bilan de la phase 13** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | +30, +1 point d'octets | **+36** ✅, 8,99 % → **10,07 %** ✅ |
  | SC-002 noms | +1 000, > 90 % | **+715** ❌ (réservoir épuisé : M 461/461 candidats, N 254/297), **88,9 %** ❌ (87,7 % des octets) |
  | SC-003 bornes et unités | +200 débuts, 50 trous nommés | **+407** débuts ✅, **150** trous nommés ✅ ; unités prouvées comme segments fixes, `match_units --check` à 0 ✅ |
  | SC-004 variadiques | déclarées, 3 exemples | **14** ✅ ; appels `njPrint` tronqués 122 → 7 ✅ |
  | SC-005 Flycast | si séance | non tenue (utilisateur indisponible) |
  | SC-006 point fixe | ≤ 3 passes | ⚠️ 3 passes, avec un reliquat de 2 champs ; confirmation à faire en phase 14 |
- **Phase 14** : spécification préparée (`specs/013-fpscr-islands-units/`), non lancée.
- **Confirmation (session suivante)** : la passe 4 ne change plus qu'une note de
  `analysis-signatures.csv` ; le point fixe de la phase 13 est confirmé.

## 2026-10-18 — Phase 14 (speckit `013-fpscr-islands-units`)

- Lancée à la reprise. Quatre sous-agents, copies `build/ghidra-p14-1..4` :
  - US1 : convention d'appel qui conserve FPSCR, et affichage `(this,...)` ;
  - US2 : intégration des propositions de [61] (îlots, variables, zone SDK, 7 débuts) ;
  - US3 : unités ;
  - US4 : slots et classes restants.
- En parallèle, un sous-agent rédige à la demande de l'utilisateur le guide d'installation de
  Flycast avec GDB sur une autre machine Linux (`docs/66`). Il couvre l'export de la
  configuration, les sauvegardes VMU Pro et la création d'un personnage de test.
- **Guide Flycast** ([66], demande de l'utilisateur), rédigé par un sous-agent en parallèle :
  - Flycast v2.6 avec `ENABLE_GDB_SERVER` ; seul `Z0` est géré, sans points d'observation ;
  - export et import de la configuration ;
  - images VMU Pro, qui ont le même format brut de 128 Kio ;
  - générateur de personnage de test. Le fichier `PSO______SYS` est chiffré avec le numéro de
    série tiré de la flash, `dc_nvmem.bin`.

  Incident signalé à l'utilisateur : une archive d'essai a embarqué les images patchées. Elle a
  été supprimée aussitôt.
- **Intégration** :
  - US4 : slots et classes ;
  - US2 : îlots et zone SDK. Les noms `db_serial_*` et `boot_sg_dpldr` cèdent la place aux noms
    exacts `scif_*` et `ntLDBrowser` ;
  - US3 : unités ;
  - US1 : convention FPSCR.
- **Point fixe** : passes 1 à 3 convergentes, passe 4 inchangée.
- **Bilan de la phase 14** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 rendu FPSCR | doubles branches ÷ 5, `(this,...)` traité | **3 094 → 608** (÷ 5,1) ✅ ; tests `cVar == '\0'` ≈ 33 500 → 3 905 ; `(this,...)` 3 091 → 1 234 ✅ |
  | SC-002 îlots et zone SDK | ≥ 80 noms d'îlots | **100** ✅ ; +368 appariements de la zone SDK, 4 contradictions tranchées, 15 débuts, 24 variables |
  | SC-003 unités | +30, ≥ 11 % | **+55** ✅, **11,31 %** ✅ |
  | SC-004 slots et classes | +80 `_vNN`, +40 vtables | **92** ✅, **43** ✅ (1 087/1 150) |
  | SC-005 point fixe | ≤ 3 passes | ✅ (convergence au 3ᵉ, confirmée au 4ᵉ) |

## 2026-10-18 — Phase 15 (speckit `014-islands-fields-feedback`)

- Lancée après la clôture de la phase 14, à la demande de l'utilisateur (« Une fois les passes
  terminées tu peux passer à la phase 15 »).
- Cinq sous-agents, copies `build/ghidra-p15-1..5` :
  - US1 : îlots tiers par lecture du code, avec la documentation du SDK ;
  - US2 : champs ;
  - US3 : retour des preuves, appels indirects FPSCR et `(this, ...)` ;
  - US4 : unités ;
  - US5 : derniers slots et classes.
- La séance Flycast reste en attente de la disponibilité de l'utilisateur.
- **Intégration** : US1 (717 noms d'îlots), US2 (+523 champs), US3 (contradictions, FPSCR des
  appels indirects, `(this, ...)`, 101 noms tirés des preuves), US4 (+42 unités, `TItemWpnScythe`
  déclaré `@unit`), US5 (+25 vtables, 42 `_vNN`).
- **Point fixe** : passe 1 (intégration), passe 2 (signatures et champs propagés, +301
  signatures ; unités régénérées : 455), passe 3 inchangée (seule la ligne d'historique).
- **Bilan de la phase 15** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 îlots | ≥ 300 noms, > 90 % | **717** ✅ ; **93,5 %** nommées (91,6 % des octets) ✅ ; échantillon 20/20 |
  | SC-002 champs | ≥ 400, ≥ 18/20 | **+523** ✅ (2 856 champs) ; **18/20** ✅ |
  | SC-003 preuves et rendu | 11/11, ≥ 80 % ; FPSCR < 300 ; `(this, ...)` < 600 | **11/11**, 91 % corrigées ✅ ; doubles branches **608 → 20** ✅ ; `(this, ...)` **1 234 → 551** ✅ |
  | SC-004 unités | ≥ 30, ≥ 12 % | **+44** (411 → 455) ✅ ; **12,04 %** ✅ ; 4 491 fonctions |
  | SC-005 slots et classes | ≥ 40 `_vNN`, ≥ 25 vtables | **42** ✅, **25** ✅ (1 112/1 150) ; noms structurels 260 → 138 |
  | SC-006 point fixe | ≤ 3 passes | ✅ (convergence à la 3ᵉ passe) |
- Signatures : 9 127 → **9 538** (47,6 %), désormais l'indicateur le plus bas : chantier
  principal de la phase 16.
- Points ouverts reportés : bornes 8C38631C / 8C3864CA (intérieur de fonctions syFbr), slot 28
  `use` de `TObjAction`/`TItem`, `TWindowDD`+0x8C (règle NaN/dénormale à restreindre),
  globales `npc_b00_*`.
- La séance Flycast reste en attente.

## 2026-10-19 — Phase 16 (speckit `015-signatures-units-residue`)

- Lancée après la clôture de la phase 15, à la demande de l'utilisateur (« Passe à la prochaine
  phase lorsque celle-ci est terminée »).
- Quatre sous-agents, copies `build/ghidra-p16-1..4` :
  - US1 : signatures (9 538, 47,6 %) ;
  - US2 : unités ;
  - US3 : reliquat des fonctions du jeu sans nom (environ 920) ;
  - US4 : points ouverts de la phase 15 et rendu.
- La séance Flycast reste en attente de la disponibilité de l'utilisateur.
- **Intégration** (relectures graine 11 : noms, signatures au désassemblage, unités) :
  - US3 : +297 noms du jeu, 27 promotions, 1 correction ([74]). Ces fonctions ne sont
    atteintes que par des tables `{chargement, libération}` : le « réservoir épuisé » de [58]
    ne valait que pour les appels directs ;
  - US4 : 4/4 points ouverts tranchés ([75]) ; 3 fausses vtables retirées (1 150 → 1 147) ;
    `(this, ...)` 545 → 271 ; doubles branches FPSCR 20 → 4 ; 5 classes de rôle ;
  - US2 : +38 unités ([73]) ;
  - US1 : signatures 9 538 → 14 012 avant propagation ([72]), règles calibrées sur les preuves.
- Reste noté : 8C010768 `TSocket_get_read_ptr` bloqué par une entrée spéculative de
  `method-names.csv` (cas unique) ; `killed_enemies_clear` (8C0C6828) est le nom de la preuve
  TEnemyKiller, à reprendre.
- **Point fixe** : passe 1 (intégration), passe 2 (+120 signatures propagées), passe 3 (5 types
  de pointeurs), passe 4 de confirmation.
- **Bilan de la phase 16** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 signatures | +1 500, > 53 %, ≥ 18/20 | **+4 662** (9 538 → 14 200), **70,9 %** ✅ ; 20/20 ✅ ; `check_types` vert |
  | SC-002 unités | ≥ 30, ≥ 13 % | **+38** (493) ✅ ; **13,15 %** ✅ ; 4 633 fonctions |
  | SC-003 reliquat du jeu | ≥ 250, ≥ 94,5 % | **+297** (+27 promus) ✅ ; **95,2 %** (92,2 % des octets) ✅ ; reliquat classé |
  | SC-004 points ouverts | 4/4 ; `(this, ...)` < 400 ; ≥ 30 structurels | **4/4** ✅ ; **271** ✅ ; 138 → **104** ✅ |
  | SC-005 point fixe | ≤ 3 passes | ⚠️ 3 passes avec un reliquat de 5 types de pointeurs ; confirmé à la 4ᵉ |
- La séance Flycast reste en attente.

## 2026-10-19 — Phase 17 (speckit `016-fields-types-units-states`)

- Lancée après la clôture de la phase 16 (enchaînement demandé par l'utilisateur).
- Quatre sous-agents, copies `build/ghidra-p17-1..4` :
  - US1 : champs ;
  - US2 : précision des types dans les signatures ;
  - US3 : unités ;
  - US4 : états d'ennemis et de boss, noms spéculatifs.
- Interruption par la limite d'usage : les quatre sous-agents ont été arrêtés puis repris
  (SendMessage) ; aucun travail perdu.
- Décision de l'utilisateur : la constante du numéro de série N1 reste visible dans
  `build/decomp` (pas de masquage).
- **Intégration** (relectures graine 11) :
  - US4 : 245 noms (104 états, 135 promotions, 6 tirés des preuves) ([79]) ;
  - US1 : +447 champs ([76]) ; `TObjBoss2Tunnel` +0x20/+0x28 corrigés ;
  - US3 : +116 fonctions recompilées, `TLightEditor` et 36 fonctions isolées ([78]) ;
  - US2 : 872 paramètres ou retours précisés ([77]) ; les fonctions `TObjBoss2Tunnel_profile_*`
    reçoivent un pointeur intérieur (`void *`).
- **Incident de la passe 1** : `check_types` a échoué sur `CreationEntry`, type de `data.h`
  cité par deux preuves. `data.h` est lu par `ApplyDataTables.java` après `ApplyTypes.java` ;
  `gen_types.py` ne reconnaît plus que les en-têtes que lisent `check_types` et `ApplyTypes`.
  Ces deux retours deviennent `void *`.
- **Point fixe** : passe 1, passe 2 (unités isolées comptées : 530 ; +140 signatures), passe 3
  (12 types de pointeurs propagés), passe 4 de confirmation.
- **Bilan de la phase 17** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 champs | ≥ 400, ≥ 18/20 | **+447** (3 330 après propagation) ✅ ; 19/20 + 1 note corrigée ✅ |
  | SC-002 précision des types | ≥ 1 500, aucune perte | **872** ❌ (impasses de [77] : ≈ 4 970 `void *` sans indice) ; aucune perte ✅ ; `check_types` vert |
  | SC-003 unités | ≥ 30, ≥ 14 % | **+37** (530) ✅ ; **14,18 %** ✅ ; 4 749 fonctions |
  | SC-004 états et promotions | ≥ 100, ≥ 95,5 % | **245** ✅ ; **96,4 %** (95,2 % des octets) ✅ |
  | SC-005 point fixe | ≤ 3 passes | ⚠️ 3 passes avec un reliquat de 12 types ; confirmé à la 4ᵉ |
- La séance Flycast reste en attente.

## 2026-10-19 — Phase 18 (speckit `017-editors-classes-sdk-fields`)

- Lancée après la clôture de la phase 17 (enchaînement demandé par l'utilisateur).
- Quatre sous-agents, copies `build/ghidra-p18-1..4` :
  - US1 : unités (éditeurs de débogage) ;
  - US2 : zone SDK et îlots (502 `FUN_`) ;
  - US3 : classes, noms structurels, `this` typé ;
  - US4 : champs.
- **Précision de l'utilisateur** : les dumps ont été pris sur un serveur newserv avec des
  patchs client actifs. Mesure : 22 dumps sur 23 sont patchés ; seul `pso-ram.bin`, la baserom,
  a un code vierge. L'état d'exécution vient donc d'une partie en ligne sur un serveur modifié.
  Portée, volume et suite dans [84] ; consigne transmise au sous-agent des champs ; audit
  prévu en phase 19.
- **Intégration** (relectures graine 11) :
  - US3 : 10 vtables nommées par rôle, noms structurels 104 → 70 ; cause du `this` non typé
    hors `TObject` trouvée (`class_layouts.py` ne traite que la famille `TObject`, [82] §3),
    correction reportée en phase 19 ; `frontend_screen_goto_isp_not_found` / `_isp_password` ;
  - US4 : +491 champs ([83]), dont 74 % de quads et sprites d'écrans frontaux ; aucune ligne ne
    repose sur les dumps ; signatures régénérées avec les noms de l'US3 (52 erreurs
    `check_types` levées) ;
  - US2 : 357 noms dans la zone SDK ([81]) ; passe instruction par instruction étendue à la
    zone SDK (14 min → 30 s) ; 4 noms `syextchk_*` remplacés par les noms exacts ;
  - US1 : +121 fonctions recompilées, `TParticleEditor` et 33 petites unités ([80]).
- **Point fixe** : passe 1, passe 2 (+261 signatures issues des noms SDK ; 564 unités), passe 3
  (1 type), passe 4 de confirmation.
- **Bilan de la phase 18** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 30, ≥ 15 % | **+34** (564) ✅ ; **15,17 %** ✅ ; 4 870 fonctions |
  | SC-002 zone SDK | ≥ 200, ≥ 97 % | **357** ✅ ; **98,1 %** (97,1 % des octets) ✅ |
  | SC-003 classes | ≥ 10 vtables, < 80 structurels | **10** ✅ (1 127/1 147) ; **70** ✅ ; `match_units --check` à 0 ✅ |
  | SC-004 champs | ≥ 400, ≥ 18/20 | **+491** (3 821) ✅ ; 20/20 ✅ (lot dominé par les quads) |
  | SC-005 point fixe | ≤ 3 passes | ⚠️ 3 passes avec 1 type de reliquat ; confirmé à la 4ᵉ |
- Signatures : 14 393 → **14 688** (73,3 %).
- La séance Flycast reste en attente ; elle servira aussi à prendre des dumps hors ligne ([84]).

## 2026-10-19 — Phase 19 (speckit `018-dumps-audit-roots-units`)

- Lancée après la clôture de la phase 18 (enchaînement demandé par l'utilisateur).
- Quatre sous-agents, copies `build/ghidra-p19-1..4` :
  - US1 : audit des faits tirés des dumps patchés ([84]) ;
  - US2 : classes hors `TObject` (dispositions, `this` typé) ;
  - US3 : unités ;
  - US4 : reliquats (charge utile 8CE08300, `__sinit`, méthodes à `this` non lu, derniers noms).
- **Intégration** (relectures graine 11) :
  - US1 : audit des dumps ([85]) ; `check_globals.py` sépare `pso-ram.bin` des dumps patchés
    en lisant les sites de patch dans les fonctions client 2OEF de newserv ; 17 globales
    corrigées, dont `npc_ai_params_table` en 8C317898 (vérifié au désassemblage : `mov.l
    lit(8C317898) ; add #2 ; mov.w @(r0,r4)`) ; 17 noms et 74 champs vivants ne tiennent que par
    des dumps patchés et sont marqués `dumps-patched`. Le chiffre de 41 « nul / constant »
    annoncé en [84] n'était pas reproductible : la règle outillée en trouve 264, dont 12
    interprétations corrigées ;
  - US4 : chargeur SEGA MAINANA recopié en 8CE08300 à la sortie du jeu, déclaré en bloc de
    données (20 fausses fonctions retirées) ; règle `entry` pour 8C010000 ; 63 noms ([88]) ;
  - US2 : 28 classes hors `TObject` avec disposition, 98/104 `this` typés, 80 champs ([86]) ;
    méthodes `TMaterialFadeAlphaSaved_*` (ex `proximity_fade_*`) ;
  - US3 : +91 fonctions recompilées, éditeurs, `TSceneSora`, tous les `__sinit` ([87]).
- Noms structurels 70 → 72 : deux destructeurs `vt8C27156C_dtor` / `vt8C271578_dtor` nommés
  sur des `FUN_` (gain de nommage, nom structurel voulu).
- **Point fixe** : passe 1, passe 2 (611 unités), passe 3 (2 champs d'accesseur, 1 type de
  `this`), passe 4 de confirmation.
- **Bilan de la phase 19** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 audit des dumps | 100 % classés, outils séparés | ✅ globales 443 indépendantes / 6 vierges / 0 patchée ; champs 72 / 45 / 17 ; 560 faits vivants ; `check_globals` vert |
  | SC-002 classes hors `TObject` | ≥ 20 classes, ≥ 80 `this` | **28** ✅ ; **98** ✅ ; `check_types` vert |
  | SC-003 unités | ≥ 30, ≥ 16 % | **+47** (611) ✅ ; **16,01 %** ✅ (marge de 96 octets) ; 4 961 fonctions |
  | SC-004 reliquats | charge utile, ≥ 98,3 % | ✅ MAINANA ; **98,5 %** (97,4 % des octets) ✅ |
  | SC-005 point fixe | ≤ 3 passes | ⚠️ 3 passes avec 3 lignes de reliquat ; confirmé à la 4ᵉ |
- La séance Flycast reste en attente ; des dumps hors ligne lèveraient les faits « dumps-patched ».

## 2026-10-19 — Phase 20 (speckit `019-consistency-signatures-units`)

- Lancée après la clôture de la phase 19 (enchaînement demandé par l'utilisateur).
- Quatre sous-agents, copies `build/ghidra-p20-1..4` :
  - US1 : cohérence preuves ↔ symboles (contrôle outillé) ;
  - US2 : signatures ;
  - US3 : unités ;
  - US4 : champs des classes de jeu.
- **Intégration** (relectures graine 11) :
  - US1 : `tools/check_proofs_symbols.py` (noms, `this`, unités, prototypes) branché en fin de
    `rebuild.sh` ; 11 contradictions corrigées ; `name_functions.py` n'est plus bloqué par une
    entrée spéculative de `method-names.csv`, une étiquette `caseD_` ou une enveloppe prouvée
    (10 adresses, dont 8C010768 `TSocket_get_read_ptr`) ; `translation_units.py` fusionne deux
    unités prouvées voisines d'une même classe ([89]) ;
  - US4 : +424 champs, 410 dans des classes de jeu ([92]) ;
  - US2 : 14 752 → 15 397 signatures, règles R15–R22 calibrées sur les preuves ([90]) ; deux
    « contradictions » signalées (8C1CA718, 8C23A2AC) vérifiées : les preuves disent bien
    `render`, pas de contradiction ;
  - US3 : +153 fonctions recompilées, 17,47 % ([91]).
- Passe 1 : le contrôle preuves ↔ symboles relève 6 contradictions ouvertes ; trois noms de
  `TAdVmuSaveCheck` restés spéculatifs prennent le nom de leur preuve ; les trois `this` se
  règlent d'eux-mêmes à la passe 2 (0 contradiction).
- **Incidents** : la machine a planté pendant la passe 2 (avant Ghidra) ; dépôt intact,
  `symbols/` remis à l'état du commit (identique à l'instantané md5), passe 2 relancée. Le
  dossier temporaire de session (`/tmp`) a été vidé : les consignes communes des sous-agents
  vont désormais dans `build/agents/common.txt`. La passe 3 a ensuite été suspendue par une
  mise en veille de la machine (3 h de mur, 3 min de CPU), puis a repris sans dommage.
- **Point fixe** : passe 1, passe 2 (637 unités, 0 contradiction), passe 3 (3 types de
  signature), passe 4 de confirmation.
- **Bilan de la phase 20** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 cohérence | 100 % contrôlé, contrôle vert | ✅ 5 114 preuves, **0 contradiction** ; contrôle dans `rebuild.sh` |
  | SC-002 signatures | ≥ 75 % | **15 428** (**77,1 %**) ✅ ; `check_types` vert |
  | SC-003 unités | ≥ 30, ≥ 17 % | **+26** unités nettes (637, après 5 fusions de doublons) ⚠️ ; **17,47 %** ✅ ; +32 unités prouvées avant fusion |
  | SC-004 champs | ≥ 400, ≥ 200 hors écrans | **+424**, **410** ✅ ; 19/20 + 1 note précisée ✅ |
  | SC-005 point fixe | ≤ 3 passes | ⚠️ 3 passes avec 3 lignes de reliquat ; confirmé à la 4ᵉ |
- La séance Flycast reste en attente.

## 2026-10-19 — Phase 21 (speckit `020-units-states-vtables-fields`)

- Lancée après la clôture de la phase 20 (enchaînement demandé par l'utilisateur).
- Consignes communes des sous-agents dans `build/agents/common.txt` (hors `/tmp`).
- Quatre sous-agents, copies `build/ghidra-p21-1..4` :
  - US1 : unités ;
  - US2 : états d'ennemis et rôles restants (jeu, modem, Kamui) ;
  - US3 : vtables anonymes et noms structurels ;
  - US4 : champs.
- **Intégration** (relectures graine 11) :
  - US3 : 10 vtables nommées par rôle, noms structurels 72 → 43 ([95]) ;
    `hot_eye_line_record_target` (ex `battle_record_kill`, vérifié : seul appelant
    `TObjHotEyeLine_run_task`) ;
  - US2 : 172 noms (32 états, 60 aides, 80 fonctions du modem) ([94]) ;
  - US4 : +421 champs, dont les diaporamas de fin et six noms perdus en phase 16 par la graine
    `handler-flow` (rétablis à la main ; graine à réparer) ([96]) ;
  - US1 : +203 fonctions recompilées, 18,69 % ; `TAdVmuSaveCheck` complète, héritage multiple
    de `TQuestListOnline` ([93]).
- Passe 1 : le contrôle preuves ↔ symboles relève 4 frontières : trois preuves isolées de la
  phase 19 et `TCameraModeVoloptCore` sont des méthodes d'une unité de classe voisine, révélées
  par les noms de cette phase. Les quatre fichiers passent en `@unit-partial` de leur classe
  (−4 unités complètes, octets inchangés).
- **Point fixe** : passe 1, passe 2 (663 unités, 0 contradiction), passe 3 inchangée.
- **Bilan de la phase 21** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 30, ≥ 18,5 % | **+26** unités nettes (663) ⚠️ ; **18,69 %** ✅ ; contrôle vert |
  | SC-002 noms | ≥ 100, ≥ 98,8 % | **172** ✅ ; **99,3 %** (99,0 % des octets) ✅ |
  | SC-003 vtables | ≥ 8, structurels < 50 | **10** (1 137/1 147) ✅ ; **43** ✅ |
  | SC-004 champs | ≥ 400 | **+421** (4 750) ✅ ; 19/20 + 1 note ✅ |
  | SC-005 point fixe | ≤ 3 passes | ✅ (convergence à la 3ᵉ passe) |
- Les unités nettes restent sous l'objectif à cause des quatre preuves rétrogradées en
  `@unit-partial`.
- La séance Flycast reste en attente.

## 2026-10-20 — Phase 22 (speckit `021-units-x2-signatures-fields`)

- Lancée après la clôture de la phase 21 (« Comme toujours, dès que c'est terminé continue la
  phase suivante »).
- Le nommage est presque achevé (99,3 %) ; la recompilation (18,69 %) est le plus gros écart :
  deux sous-agents se partagent les unités par moitié du jeu.
- Quatre sous-agents, copies `build/ghidra-p22-1..4` :
  - US1 : unités 8C010000–8C14FFFF ;
  - US2 : unités 8C150000–8C28FFFF ;
  - US3 : signatures ;
  - US4 : champs et graine `handler-flow`.
- Interruption par la limite d'usage : les quatre sous-agents ont été arrêtés puis repris
  (SendMessage) ; aucun travail perdu.
- **Intégration** (relectures graine 11) :
  - US4 : graine `handler-flow` indexée par (adresse, registre) et traversant les casts : les
    six champs perdus en phase 16 reviennent seuls ; 504 fonctions d'aide rattachées à la
    famille de leurs appelants (jauge `TWindowPartGauge` dans la disposition) ; +430 champs
    ([100]) ;
  - US3 : 15 573 → 16 847 signatures (règles R23–R25) ; une signature `void` fausse retirée
    (`sd_pstm_transfer_end_callback`, indécidable entre `return g();` et `g();`) ([99]) ;
  - US2 : +126 fonctions, 16 unités complètes ; `TAdSerialRegister_leave_done` ([98]) ;
  - US1 : +132 fonctions, 25 unités complètes ([97]).
- **Erreur d'intégration** : le commit de l'US2 (`git add tests/mwshc`) a emporté 27 fichiers de
  l'US1 encore en cours ; le commit suivant ajoute le reste et le signale. Règle : quand deux
  chantiers écrivent `tests/mwshc` en parallèle, ne commiter que les fichiers listés par le
  chantier qui rend.
- **Point fixe** : passe 1, passe 2 (704 unités), passe 3 (35 types de pointeurs propagés par les
  méthodes d'aide, sans oscillation), passe 4 (1 champ typé par ces pointeurs), passe 5 (note
  d'une signature), passe 6 inchangée. La propagation des 504 méthodes d'aide décroît d'une
  passe à l'autre.
- **Bilan de la phase 22** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 20,5 %, ≥ 50 unités | **20,55 %** ✅ ; **+41** unités (704) ⚠️ ; 5 575 fonctions ; 0 contradiction |
  | SC-002 signatures | ≥ 80 % | **16 871** (**84,3 %**) ✅ ; `check_types` vert |
  | SC-003 champs et graine | graine rétablie, ≥ 400, ≥ 18/20 | ✅ graine ; **+435** (5 185) ✅ ; 20/20 ✅ |
  | SC-004 point fixe | ≤ 3 passes | ❌ convergence décroissante, point fixe à la 6ᵉ passe |
- La séance Flycast reste en attente.

## 2026-10-20 — Phase 23 (speckit `022-units-x2-signatures-fields-2`)

- Lancée après la clôture de la phase 22 (enchaînement demandé par l'utilisateur).
- Même organisation qu'en phase 22 : deux sous-agents se partagent les unités par moitié du jeu,
  un troisième les signatures, un quatrième les champs ; copies `build/ghidra-p23-1..4`.
- Chaque chantier d'unités liste ses fichiers ; l'agent principal ne commite que ceux-là.
- Interruption par la limite d'usage (US2) : repris par SendMessage ; aucun travail perdu.
- **Intégration** (relectures graine 11) :
  - US4 : +426 champs (jauge `TWindowPartGauge` nommée) ([104]) ;
    `TAdGuildCardLoad_save_system_settings` (ex `save_list_cursor`) ;
  - US3 : 16 871 → 17 821 signatures ; le flot suit les tables de `switch` denses (458 fonctions
    coupées au saut) ; règles R26–R30 ; 11 signatures retirées, justifiées ([103]) ;
  - US1 : +180 fonctions, 20 unités complètes ([101]) ; `TOQuestTriggerBase_set_param` ;
  - US2 : +250 fonctions, 24 unités complètes ([102]). Cette fois, chaque chantier d'unités
    n'a commité que ses fichiers listés.
- **Deux décompilations en échec**, apparues avec cette phase et corrigées :
  - 8C008300 (« Unable to resolve constructor ») : tampon de `maigo.bin` pris pour une fonction
    d'un octet ; `function_bounds.py` le supprime (`DATA_BUFFERS`) ;
  - 8C3B3230 `njCnkEasyMultiVertexVNDepthQueue` (« Overlapping input varnodes ») : R26 lui
    donnait quatre paramètres flottants sur fr4..fr7, que `fipr` lit comme un seul vecteur ;
    `synth.py` refuse les paramètres flottants du flot si la fonction contient `fipr` ou `ftrv`
    (9 signatures retirées). Le message du commit de la passe 2 annonçait à tort « 0 failed ».
  La passe 3 a été arrêtée et relancée : elle avait démarré pendant la modification de
  `synth.py`.
- **Point fixe** : passe 1, passe 2 (748 unités), passe 3 inchangée ; export : 20 009 fonctions,
  **0 échec**.
- **Bilan de la phase 23** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 22,5 %, ≥ 40 unités | **22,59 %** ✅ ; **+44** unités (748) ✅ ; 6 005 fonctions ; 0 contradiction |
  | SC-002 signatures | ≥ 87 % | **17 840** (**89,2 %**) ✅ ; `check_types` vert |
  | SC-003 champs | ≥ 400, ≥ 18/20 | **+437** (5 622) ✅ ; 20/20 ✅ |
  | SC-004 point fixe | ≤ 3 passes | ✅ (convergence à la 3ᵉ passe) |
- La séance Flycast reste en attente.

## 2026-10-20 — Phase 24 (speckit `023-units-x2-signatures-fields-3`)

- Lancée après la clôture de la phase 23 (enchaînement demandé par l'utilisateur).
- `rebuild.sh` échoue désormais si l'export C contient une décompilation ratée (après avoir
  écrit toutes les sorties), pour que les cas de la phase 23 ne passent plus inaperçus.
- Même organisation : deux chantiers d'unités par moitié du jeu, un de signatures, un de champs ;
  copies `build/ghidra-p24-1..4`.
- Interruption par la limite d'usage (US3) : repris par SendMessage ; aucun travail perdu.
- **Intégration** (relectures graine 11 ; chaque chantier d'unités commité sur sa seule liste de
  fichiers) :
  - US4 : +413 champs ; noms génériques d'état (`state_counter`, `state_angle`) seulement s'ils
    sont vrais dans tous les états qui écrivent le champ ([108]) ;
  - US2 : +362 fonctions, 23 unités complètes, `quest_opcodes` 350/400 ([106]) ;
  - US1 : +148 fonctions, 20 unités complètes ([105]) ;
  - US3 : 17 840 → 18 228 signatures (appels virtuels vers un slot connu, `vcalls.py`) ;
    vérification Ghidra : 446 fonctions nouvelles ou changées, 0 échec de décompilation ([107]).
- Passe 1 : une contradiction `this` en 8C0F38B4 (méthode prouvée de `TObjEneDD_Damage`, `this`
  typé `TAdDialing` par la forme des accès) ; `gen_types.py` : pour `this`, la classe d'une
  preuve `def` connue l'emporte (une seule signature change) ; `TObjEneDD_Damage_set_owner`.
- **Point fixe** : passe 1, passe 2 (791 unités, 0 contradiction, 0 échec), passe 3 (2 types
  suivent le renommage), passe 4 de confirmation.
- **Bilan de la phase 24** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 24,5 %, ≥ 40 unités | **25,32 %** ✅ ; **+43** (791) ✅ ; 6 515 fonctions ; 0 contradiction |
  | SC-002 signatures | ≥ 91 %, 0 échec | **18 263** (**91,3 %**) ✅ ; 0 décompilation en échec ✅ |
  | SC-003 champs | ≥ 400, ≥ 18/20 | **+412** (6 034) ✅ ; 20/20 ✅ |
  | SC-004 point fixe | ≤ 3 passes | ⚠️ 3 passes avec 2 types de reliquat ; confirmé à la 4ᵉ |
- La séance Flycast reste en attente.

## 2026-10-20 — Phase 25 (speckit `024-units-x2-globals-fields`)

- Lancée après la clôture de la phase 24 (enchaînement demandé par l'utilisateur).
- Mesure : l'export référence 9 517 globales `DAT_` sans nom (45 291 accès) pour 449 globales
  nommées ; le chantier des signatures (91,3 %) cède la place à un chantier des globales.
- Quatre sous-agents, copies `build/ghidra-p25-1..4` : unités (deux moitiés), globales, champs.
- Interruption : trois des quatre sous-agents (unités ×2, champs) arrêtés par la limite d'usage
  hebdomadaire. L'utilisateur demande ensuite plus d'économie (« moins de sous-agents ») :
  - le travail des deux chantiers d'unités est finalisé par l'agent principal, sans reprise des
    sous-agents ([109]) : les fonctions en échec de trois fichiers en cours perdent leur `@addr`
    (unités `@unit-partial`), un fichier est sorti vers `build/p25-wip/` ;
  - le chantier des champs est abandonné (aucune ligne intégrée).
- **Intégration** :
  - US3 : 449 → 1 706 globales nommées ; 1 214 globales du SDK tirées des relocations DIR32 des
    fonctions SDK identiques à l'octet (provenance `sdk-reloc`), 43 globales du jeu par leurs
    écrivains et lecteurs ; 39 % des accès `DAT_` de l'export couverts ([111]) ;
  - US1+US2 : +263 fonctions recompilées (6 778), 27,55 % des octets du jeu.
- **Point fixe** : passe 1 (globales appliquées), passe 2 (816 unités), passe 3 sans changement de
  `symbols/`. L'export C varie encore sur deux zones (`TBoss1Dragon`, une fonction de `ninja`) :
  le décompilateur lit tantôt `0.0`, tantôt `_DAT_8c290188` à la même adresse (globale qui
  chevauche un symbole plus petit) ; oscillation de Ghidra, pas de nos symboles. Impasse notée.
- **Bilan de la phase 25** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 27 %, ≥ 40 unités | **27,55 %** ✅ ; **+25** (816) ❌ ; 6 778 fonctions ; 0 contradiction ✅ |
  | SC-002 globales | ≥ 500, ≥ 35 % des accès | **+1 257** (1 706) ✅ ; **39 %** ✅ |
  | SC-003 champs | ≥ 400, ≥ 18/20 | ❌ chantier abandonné (économie d'usage) ; 6 034 champs |
  | SC-004 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 décompilation en échec |
- La séance Flycast reste en attente.

## 2026-10-21 — Phase 26 (speckit `025-units-game-globals`)

- Lancée après la clôture de la phase 25. Consigne d'économie : deux sous-agents seulement
  (unités sur tout le jeu, globales du jeu), copies `build/ghidra-p26-1..2`.
- **Intégration** :
  - US2 : 1 706 → 2 122 globales (+416 du jeu, dont 46 tableaux de statiques) ; jetons `DAT_8c…`
    de l'export : 55,1 % des accès de fin de phase 24 couverts ; échantillon 18/20 (deux noms
    rendus plus neutres) ([113]) ;
  - US1 : arrêté tôt par économie : +71 fonctions (6 849), 820 unités complètes (+4), 4 unités
    partielles nouvelles ; six patterns versés dans [45] ([112]). Une exception `this` justifiée
    (8C1DC074 : le premier argument est une ligne d'information, la signature d'analyse est
    fausse ; même doute sur 8C1DBFF4). Trois noms d'analyse prouvés passent en `probable`.
- **Point fixe** : passe 1 (globales appliquées), passe 2, passe 3 (un type de paramètre suit le
  prototype prouvé, 8C161E64), passe 4 sans changement de `symbols/`. L'export C oscille toujours
  sur `TBoss1Dragon` et `ninja` (impasse de la phase 25).
- Point ouvert : 137 globales nommées ici portent un autre nom local (`g_8C…`) dans des fichiers
  de `tests/mwshc/units/` ; aucun outil ne les contrôle.
- **Bilan de la phase 26** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 29 %, +30 unités | **28,02 %** ❌ ; **+4** (820) ❌ ; 0 contradiction ouverte ✅ |
  | SC-002 globales | +400 du jeu, ≥ 50 % des accès | **+416** ✅ ; **55,1 %** ✅ ; 18/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ⚠️ 3 passes avec 1 type de reliquat, confirmé à la 4ᵉ ; 0 échec ✅ |
- La séance Flycast reste en attente.

## 2026-10-21 — Phase 27 (speckit `026-units-fields-15`)

- Lancée après la clôture de la phase 26 ; deux sous-agents (économie), sans copie Ghidra.
- **Intégration** :
  - US2 : 6 034 → 6 440 champs (+406, 240 classes) ; le lot abandonné de la phase 25
    (`build/p25-us4/lot01.txt`) est revalidé sur l'état courant puis intégré ; échantillon 20/20 ;
    export réécrit identique à l'octet ([115]) ;
  - US1 : +122 fonctions (6 971), 28,83 % des octets, 835 unités (+15) ; noms locaux des
    globales alignés sur `globals.csv` dans 170 fichiers de preuve (178 adresses, aucun octet
    changé ; 4 noms `sel$NN` de statiques locales gardés) ; six patterns versés dans [45] ([114]).
    Impasse : 8C157EA8 et 8C157FA8 (`TObjGoalWarpAncient`), déplacement du premier champ chargé
    trop tôt par les trois compilateurs.
- Noms de globales déduits par US1, non appliqués (à reprendre) : 8C4ECFA4
  `tekker_weapon_favored`, 8C3288E8 `section_favored_group`, 8C428D5C (champ +4 `section_id`).
  Les en-têtes `tests/mwshc/include/` gardent d'anciens noms (`pad_8C42D6A0` = `pad_system`).
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/`.
- **Bilan de la phase 27** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 28,8 %, +15, ≥ 100 noms alignés | **28,83 %** ✅ ; **+15** (835) ✅ ; **178** ✅ ; 0 contradiction ouverte ✅ |
  | SC-002 champs | ≥ 400, ≥ 18/20 | **+406** (6 440) ✅ ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-21 — Phase 28 (speckit `027-units-globals-5`)

- Lancée après la clôture de la phase 27 ; deux sous-agents (économie).
- **Intégration** :
  - US2 : 2 122 → 2 446 globales (+324 : statiques du SDK nommées par rôle et préfixe de module,
    `game_camera`, tampons du numéro de série et de la clé d'accès, les trois noms de [114]) ;
    66,7 % des accès `DAT_` de l'export de fin de phase 24 couverts ; 0 échec de décompilation.
    Échantillon 17/20 (trois noms corrigés) sous le seuil : relecture complémentaire de
    l'agent principal 10/10 (graine 11), soit 27/30, accepté. En-têtes de preuve alignés
    (`pad_system` dans `include/pad.h`, 57 unités adaptées, aucun octet changé) ([117]) ;
  - US1 : arrêté tôt par économie : +63 fonctions (7 034), 29,46 %, 844 unités (+9) ; sept
    patterns versés dans [45] ([116]). Prochaine piste : `TOSwitchAttack` (792 octets).
- Points à reprendre : nom de 8C220664 (`TWindowBase_draw_cursor`, le premier argument est un
  état de rendu) ; 8C21AB00, 8C21ABC8, 8C21AC4C prouvées sans paramètre mais appelées avec `this`.
- **Point fixe** : passe 1, passe 2 (une note de champ suit un prototype), passe 3 sans
  changement de `symbols/`.
- **Bilan de la phase 28** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 29,6 %, +15 | **29,46 %** ❌ ; **+9** (844) ❌ ; 0 contradiction ouverte ✅ |
  | SC-002 globales | +300, ≥ 63 %, ≥ 18/20, 0 échec | **+324** ✅ ; **66,7 %** ✅ ; 17/20 + 10/10 ⚠️ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-21 — Phase 29 (speckit `028-units-signatures-8`)

- Lancée après la clôture de la phase 28 ; deux sous-agents (économie).
- **Intégration** :
  - US2 : 18 300 → 18 602 signatures (93,0 %) ; règles W1–W6 calibrées sur les preuves (nom
    décoré C++, souches sans appelant, fonctions `FUN_`, paramètre rendu, appel indirect mêlé à
    une constante, preuve `decl` du SDK confirmée par l'en-tête) ; 66/66 lignes nouvelles avec
    preuve concordantes ; 0 échec de décompilation ; quatre règles sous 95 % non appliquées.
    8C1DC074 → `info_line_set_text` (l'exception `this` est retirée) ; 8C220664 →
    `window_draw_blinking_cursor` (r4 = état de rendu) ; 8C21AB00/8C21ABC8/8C21AC4C sont des
    méthodes qui ne lisent pas `this` (signature `(void)` gardée) ([119]) ;
  - US1 : arrêté tôt par économie : +73 fonctions (7 107), 29,87 %, 846 unités (+2 :
    `TOSwitchAttack`, `TObjCityDoor`), cinq unités partielles ; impasse commune : adresse d'une
    globale chargée tôt dans un constructeur, registre différent ([118]).
- **Passe 1** : trois contradictions transitoires. Le sous-agent avait régénéré
  `function-names.csv` dans l'arbre ; les anciens noms posés dans Ghidra n'y figuraient plus et
  `name_functions.py` les a protégés : les deux fonctions sont restées `FUN_`. Résolu à la
  passe 2 (un nom `FUN_` est remplaçable). Leçon : ne pas versionner un `function-names.csv`
  régénéré hors reconstruction.
- **Point fixe** : passes 1 à 3 (noms puis signatures qui les suivent), passe 4 sans changement de
  `symbols/` ; 0 contradiction, plus aucune exception justifiée.
- Choix laissé ouvert ([119]) : 68 adresses dont la preuve `def` est plus courte que la `decl`
  d'un appelant prouvé ; la forme libre P2.9 l'emporte toujours.
- **Bilan de la phase 29** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 30,2 %, +12 | **29,87 %** ❌ ; **+2** (846) ❌ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 18 600, ≥ 95 %, 0 échec, ≥ 18/20 | **18 606** ✅ ; 66/66 ✅ ; 0 échec ✅ ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ⚠️ 4 passes (renommages transitoires) ; 0 échec ✅ |
- La séance Flycast reste en attente.

## 2026-10-21 — Phase 30 (speckit `029-units-fields-16`)

- Lancée après la clôture de la phase 29 ; deux sous-agents (économie) ; objectif des unités
  ramené au rythme observé des phases 26 à 29.
- **Intégration** :
  - US1 : +37 fonctions (7 144), 30,27 %, 852 unités (+6, toutes jamais tentées : `TBoss2Fin`,
    `TBoss2PhotonBullet`, `TObjVoloptPillar`, `TLoadingCur`, `TWindowSubSymbolChatHelp`,
    `TEndingBack`) ; tentative bornée sur l'impasse commune des constructeurs (adresse de
    globale chargée tôt : r12 dans l'image, r3 avec mwshc) : **négative** (21 formes de source,
    -O2 à -O4, trois compilateurs), consignée dans [45] §9 ([120]) ;
  - US2 : +239 champs (6 679), dont 208 composantes `NJS_QUAD_TEXTURE` des quads de menus (impasse
    de [104] et [108], écartés sans motif de fond) ; **réservoir épuisé** : 546 champs anonymes
    restent, dont 333 écrits sans lecteur (non nommables par règle) et 102 jamais accédés dans le
    code ([121]).
- Point à reprendre : `TCameraCtrl_apply_behavior_goal` (8C0A0ED0) reçoit l'objet de mode actif,
  pas `camera_ctrl` : préfixe de classe à retirer.
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/` ; 0 contradiction.
- **Bilan de la phase 30** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 30,2 %, +6 | **30,27 %** ✅ ; **+6** (852) ✅ ; 0 contradiction ✅ |
  | SC-002 champs | ≥ 400, ≥ 18/20 | **+239** ❌ (réservoir épuisé) ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- Les chantiers de champs de 400 ne sont plus possibles ; la séance Flycast reste en attente.

## 2026-10-21 — Phase 31 (speckit `030-units-globals-6`)

- Lancée après la clôture de la phase 30 ; deux sous-agents (économie). 8C0A0ED0 renommée
  `camera_apply_behavior_goal` par l'agent principal (r4 = objet de mode de caméra, [121] §4).
- **Intégration** :
  - US2 : 2 446 → 2 749 globales (+303 : tables de pointeurs de méthodes, extension de
    périphérique Kamui, statiques du modem et de Ninja chunk ; `ver2_features_enabled` 8C2EE530 et
    `camera_modes` 8C30ED28, impasses de [117]) ; 76,2 % des accès `DAT_` de l'export de fin de
    phase 24 couverts ; 8 structures ajoutées à `symbols/types/globals.h` (fichier tenu à la main) ;
    échantillon 20/20 ([123]) ;
  - US1 : +55 fonctions (7 199), 30,89 %, 858 unités (+6, toutes jamais tentées : `TObjVoloptMissile`,
    `TObjVoloptCage`, `TTecGrants`, `TTecRaZonde`, `TTecGiFoie`, `TTecFoie`) ; P8.56–P8.59 ([122]).
    Pistes : `TTecRaBarta`, `TTecMegid`, `TTecBarta`, `TTecGiBarta` (même forme que `TTecFoie`).
- **Point fixe** : passe 1 (globales, renommage), passe 2 (signatures et champs suivent), passe 3
  sans changement de `symbols/` ; 0 contradiction.
- **Bilan de la phase 31** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 30,7 %, +6 | **30,89 %** ✅ ; **+6** (858) ✅ ; 0 contradiction ✅ |
  | SC-002 globales | +300, ≥ 75 %, ≥ 18/20, 0 échec | **+303** ✅ ; **76,2 %** ✅ ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 32 (speckit `031-units-signatures-9`)

- Lancée après la clôture de la phase 31 ; deux sous-agents (économie).
- **Intégration** :
  - US1 : +40 fonctions (7 239), 31,69 %, 865 unités (+7 techniques : Barta, Gi Barta, Ra Barta,
    Megid, Zonde, Gi Zonde, Ra Foie) ; P8.60–P8.65 (dont le littéral flottant à un ulp près) ;
    deux bogues probables de l'original reproduits (éclairs de Gi Zonde et de Zonde) ([124]) ;
  - US2 : 18 609 → 18 887 signatures (94,4 %) ; le flot suit la fraîcheur de fr0 ; règles X1–X4,
    X6–X11 (76/78 lignes concordantes avec les preuves) ; X5 retirée (7/13) ; 0 échec de
    décompilation ; échantillon 20/20 ; P2.44, P2.45 ([125]).
- Choix laissé ouvert ([125]) : « rN fixé à tous les sites » (≈ 300 fonctions) ; la forme
  minimale P2.9 des preuves `def` contredit la `decl` des appelants prouvés.
- **Point fixe** : passe 1, passe 2 (notes `decl` → `def`), passe 3 sans changement de
  `symbols/` ; 0 contradiction.
- **Bilan de la phase 32** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 31,4 %, +6 | **31,69 %** ✅ ; **+7** (865) ✅ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 18 860, ≥ 95 %, 0 échec, ≥ 18/20 | **18 887** ✅ ; 97 % ✅ ; 0 échec ✅ ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 33 (speckit `032-units-globals-7`)

- Lancée après la clôture de la phase 32 ; deux sous-agents (économie).
- **Intégration** :
  - US1 : arrêté tôt par économie : +27 fonctions (7 266), 32,00 % ; aucune unité complète
    nouvelle : `TTecLuker` 22/23 (un registre d'écart), `TTecCtrl` 8/11 (`tech_get_level_params`
    prouvée, deux fonctions identiques à l'allocation de registres près) ; P8.67, P8.68 ([126]) ;
  - US2 : 2 749 → 3 592 globales (+843 : statiques des bibliothèques, paramètres de bataille de
    12 ennemis, 121 rectangles de fenêtres, 287 noms locaux des preuves vérifiés au code, tables
    des techniques) ; 83,0 % des accès couverts ; échantillon 20/20 ; P8.66 ([127]).
- **Passe 1** : `data_tables.py --check` refuse la globale `quest_bgm_file_names` (8C336848), qui
  recouvre la table de données `certain` du même nom ; ligne retirée de `globals.csv` (3 591).
  Leçon : le chantier des globales doit exclure les adresses de `data-tables.csv`.
- Point non tranché : 8C47A594 (`boss1_eff_model` dans une preuve, `dark_gunner_assets[1]` dans
  `globals.csv`).
- **Point fixe** : passe 1 (relancée), passe 2 (deux notes de champs), passe 3 sans changement de
  `symbols/` ; 0 contradiction.
- **Bilan de la phase 33** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 32,3 %, +6 | **32,00 %** ❌ ; **+0** (865) ❌ ; 0 contradiction ✅ |
  | SC-002 globales | +250, ≥ 82 %, ≥ 18/20, 0 échec | **+842** ✅ ; **83,0 %** ✅ ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 34 (speckit `033-units-signatures-10`)

- Lancée après la clôture de la phase 33 ; deux sous-agents (économie).
- **Intégration** :
  - US1 : arrêté tôt par économie : +61 fonctions (7 327), 32,46 %, 868 unités (+3 :
    `TDuelEffectString`, `TLensFlare`, `TAdVmuSpace`) ; `TAdNetModeSelect` et `TBoss2Joint` à une
    fonction près ; douze des 27 unités à une fonction près relèvent de l'impasse des
    constructeurs ; piste : constructeurs jumeaux de `TOMineIcon01..04` ; P8.69–P8.72 ([128]).
    Cinq fonctions renommées en méthodes de `TAdVmuSpace` d'après leur preuve ;
  - US2 : 18 888 → 19 120 signatures ; Y1 (registre écrit pour l'appel à chaque site : argument
    non lu ; 51/51 sur les sources qui contraignent les octets) tranche l'impasse de [125] contre
    la forme minimale P2.9 des `def` (qui ne contraignent pas l'arité) : accepté, les `def`
    gardent la priorité ; Y2 ; P2.46 ([129]).
- Incident : le chantier des signatures a remis `symbols/proofs.csv` à HEAD (`git checkout`)
  pendant le travail de l'US1 ; les 61 lignes ont été réécrites et vérifiées avant intégration.
- **Point fixe** : passe 1, passe 2 (signatures des méthodes renommées), passe 3 sans changement
  de `symbols/` ; 0 contradiction.
- **Bilan de la phase 34** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 32,5 %, +6 | **32,46 %** ❌ (à 720 octets) ; **+3** (868) ❌ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 19 090, ≥ 95 %, 0 échec, ≥ 18/20 | **19 127** ✅ ; 51/51 ✅ ; 0 échec ✅ ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 35 (speckit `034-units-globals-8`)

- Lancée après la clôture de la phase 34 ; deux sous-agents (économie) ; consigne ajoutée : aucun
  `git checkout`/`restore` hors de son chantier (incident de la phase 34).
- **Intégration** :
  - US2 : 3 591 → 4 041 globales (+450) ; 87,6 % des accès couverts ; adresses de
    `data-tables.csv` exclues (`data_tables --check` vert) ; 8C47A594 tranchée en
    `TObjEneDarkGunner_model` ; trois retypages (`dark_gunner_assets` en `f32` comme la preuve) ;
    échantillon 19/20 puis 20/20 (borne de `qop_ba_respawn_mode_values`) ([131]) ;
  - US1 : arrêté tôt par économie : +27 fonctions (7 354 du jeu ; `run_proofs.sh` en compte 6
    hors du jeu), 32,69 %, 871 unités (+3 : `TObjEneDf2Bringer_Eff_TpAbsorb1`, LZSS d'Okumura,
    texte borné) ; constructeur `TOMineIcon01` diagnostiqué : mwshc réutilise r14 dès que
    `entry` meurt, l'image le garde ; aucune forme ne le garde vivant sans code ; P2.47, P7.36,
    P7.37, P8.73–P8.75 ([130]).
- Points à reprendre : `bringer_laser_set_origin` (méthode de `TObjEneDf2Bringer_Eff_Laser`) ;
  `text_draw_scale_z` (f32[2]) recouvre deux variables (8C4ECF64, 8C4ECF68).
- **Point fixe** : passe 1, passe 2 (notes), passe 3 sans changement de `symbols/` ;
  0 contradiction.
- **Bilan de la phase 35** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 33,0 %, +6 | **32,69 %** ❌ ; **+3** (871) ❌ ; 0 contradiction ✅ |
  | SC-002 globales | +250, ≥ 87 %, ≥ 18/20, 0 échec | **+450** ✅ ; **87,6 %** ✅ ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 36 (speckit `035-units-naming-residue-3`)

- Lancée après la clôture de la phase 35 ; deux sous-agents (économie). La recherche d'un autre
  build du compilateur étant épuisée ([50]), le second chantier porte sur le résidu de nommage
  (dernier lot en phase 21, [88]) plutôt que sur l'impasse des registres.
- **Intégration** :
  - US2 : 91 des 121 `FUN_` nommés par le code (54 lignes `speculative` relues et promues, dont
    17 corrigées ; 37 lignes nouvelles du SDK : Sofdec, Kamui `fballoc`, `njsprite`, `kmtex`…) ;
    `sdSndMemWriteSint32`/`Uint32` établies par les relocations (conflit de [81] levé) ; vtable
    8C2823C4 = `TWindowPartIconRow` ; cinq vtables jamais construites et quatre tables de fonctions
    C en impasse ; échantillon 20/20 ([133]). Après reconstruction : 19 975 fonctions nommées
    (99,8 %), 30 `FUN_`, 39 noms structurels, 1 138/1 147 vtables ;
  - US1 : arrêté tôt par économie : +64 fonctions (7 418), 33,06 %, 876 unités (+5 :
    `TItemWpnYasuMachineGun`, `TCineCtrl`, `TODoorCave03`, `TItemWpnPsychowand`,
    `TItemEffNeedle`) ; quatre unités à une fonction près ; P2.48, P4.37, P7.38, P8.76, P8.77
    ([132]).
- Points à reprendre : `TBoss1Dragon_models` (8C47941C) signalée comme données de mouvement par
  US2, mais l'export montre aussi un modèle écrit par `load_assets` : non tranché ; quatre
  « vtables » (8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20) sont des tables de fonctions C, à sortir
  du dénominateur (`find_vtables.py`).
- Incident : `coverage.py --help` et `match_sdk_libs.py --help` écrivent dans `symbols/` (les
  options `--help` ne sont pas gérées) ; fichiers restaurés par l'agent ; à corriger dans les
  outils.
- **Point fixe** : passe 1 (noms appliqués), passe 2 (signatures et champs suivent), passe 3 sans
  changement de `symbols/` ; 0 contradiction.
- **Bilan de la phase 36** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 33,2 %, +5 | **33,06 %** ❌ ; **+5** (876) ✅ ; 0 contradiction ✅ |
  | SC-002 résidu | ≥ 80 `FUN_`, ≥ 3 vtables, ≥ 18/20 | **91** ✅ ; **1** ❌ (impasses) ; 20/20 ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 37 (speckit `036-units-globals-9`)

- Lancée après la clôture de la phase 36 ; deux sous-agents (économie). Avant le lancement :
  `coverage.py` et `match_sdk_libs.py` affichent leur aide sur `--help` au lieu d'écrire dans
  `symbols/` (incident de la phase 36).
- **Intégration** :
  - US2 : 4 041 → 4 417 globales (+376 : 158 littéraux de chaîne `str_*`, constantes de la saisie
    de mots, brouillard, BGM à parties, statiques du jeu et des bibliothèques) ; 90,3 % des accès
    couverts ; 8C47941C tranchée : `TBoss1Dragon_bp_movement` (`BattleParamMovement *[3]`, rempli
    par `battle_param_get_movement_data`, [133] avait raison) ; `vm_quest_file2_done`,
    `buProgMaxTbl u32[4][20]` ; échantillon 20/20 ; P8.78 ([135]) ;
  - US1 : arrêté tôt par économie : +29 fonctions (7 447), 33,49 %, 883 unités (+7 :
    `TItemWpnFreezeBeam`, `TWindowPartTexture`, `TWindowPartGauge`, `TODragonflyMachine01`,
    `TObjCityDoor_Lobby`, `TItemWpnOriginalName`, `TWindowPartShortcut` dont le dessin bloqué
    depuis la phase 25 passe) ; P3.18, P5.17, P6.15, P8.79 ([134]).
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/` ; 0 contradiction.
- **Bilan de la phase 37** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 33,6 %, +5 | **33,49 %** ❌ (à 1 940 octets) ; **+7** (883) ✅ ; 0 contradiction ✅ |
  | SC-002 globales | +250, ≥ 90 %, ≥ 18/20, 0 échec | **+376** ✅ ; **90,3 %** ✅ ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 38 (speckit `037-units-signatures-11`)

- Lancée après la clôture de la phase 37 ; deux sous-agents (économie).
- **Intégration** :
  - US1 : +26 fonctions (7 473), 33,91 %, 890 unités (+7 : `TObjLuker`, `TObjSinBoard`,
    `TSeqVarsEdit_8C17762C`, `TObjDFEnding`, `TObjBoss2CeilJunk`, `TObjChip`,
    `TCameraModeVoloptCore`) ; P2.49, P5.18, P6.16, P6.17, P7.39, P7.40, P8.80 à P8.82 ([136]) ;
  - US2 : arrêté tôt par économie : 19 129 → 19 214 signatures (96,0 %) ; flux suivi dans les
    grands cadres `mwshc` (Z1) et les `switch` SHC par `braf` (Z2), prototypes du runtime
    CodeWarrior (Z3), familles de tables de fonctions C (Z4, Z5) ; échantillon 20/20 ; P2.50,
    P7.41 ([137]). Lignes existantes changées : `PP_fsm_send` rend `s16` (son appelant lit le
    retour) ; `TProtocol_send_pso_data` et `_data2` nomment `this` ; `player_rebuild_inventory`
    reçoit un `TObjPlayer *`. 8C1D02CC reste « à relire » (`follow_core` contre
    `TCameraModeVoloptCore_frame_core`).
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 décompilation en échec.
- **Bilan de la phase 38** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 33,9 %, +5 | **33,91 %** ✅ ; **+7** (890) ✅ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 19 310, ≥ 95 %, 0 échec | **19 214** ❌ (arrêt par économie) ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- Restent ouvertes : 51 fonctions recevant une structure par valeur ; en-têtes Katana bloqués par
  une sauvegarde de contexte. La séance Flycast reste en attente.

## 2026-10-22 — Phase 39 (speckit `038-units-globals-10`)

- Lancée après la clôture de la phase 38 ; deux sous-agents (économie).
- **Intégration** :
  - US2 : 4 417 → 4 679 globales (+262 : tables constantes du jeu, états du lobby, des quêtes,
    des objets, des ennemis et du son, Kamui/Ninja, gestionnaire mw, PPP/DNS/DHCP/TCP, Shinobi) ;
    92,70 % des accès `DAT_` couverts ; échantillon 17/20, trois lignes corrigées ; ma relecture
    de 10 lignes (graine 11) : 10/10 ; 27 tableaux bornés par l'écart à l'adresse suivante, à
    confirmer ; P8.83, P8.84 ([139]) ;
  - US1 : +73 fonctions (7 546), 34,31 %, 895 unités (+5 : `TObjBgmCol_8C1AA1EC`,
    `THunterGuildSeqOnline_Client`, `TLoadCtrl_8C189EFC`, `TEndingScene`, `TObjDFUsoTower`) ;
    partielles `TObjPlayerEnding` (constructeur à 6 octets d'ordonnancement) et
    `TQuestListOnline` (16/23) ; P2.51, P7.42 à P7.44, P8.85, P8.86 ([138]). Signatures à reporter
    (8C01D020, 8C1A7AB8, `TObjDFEnding_draw_player`) et noms de globales proposés ([138] § 5) :
    confiés à la phase 40.
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 décompilation en échec.
- **Bilan de la phase 39** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 34,3 %, +5 | **34,31 %** ✅ ; **+5** (895) ✅ ; 0 contradiction ✅ |
  | SC-002 globales | +250, ≥ 92 %, ≥ 18/20, 0 échec | **+262** ✅ ; **92,7 %** ✅ ; 17/20 ❌ (corrigé ; relecture 10/10) ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 40 (speckit `039-units-signatures-12`)

- Lancée après la clôture de la phase 39 ; deux sous-agents (économie).
- **Intégration** :
  - US1 : +56 fonctions (7 602), 34,77 %, 899 unités (+4 : `TQuestListOnline` complétée,
    `unit_8C207F98`, `str_TFileServer`, `str_SET_8C1864D0`) ; partielle
    `str_can_t_create_ADXT_BGM_d` (13/14) ; `snd_bgm_update_variant_switch` (8C1009F8) : 101
    octets d'écart de registres, étiquette retirée ; les 16 preuves de phase 39 de
    `TQuestListOnline` ne disent plus « partielle » ; P2.52, P4.38, P4.39, P5.19, P7.45, P8.87 à
    P8.89 ([140]) ;
  - US2 : 19 217 → 19 292 signatures (96,4 % ; +77, 2 lignes `void` fausses retirées,
    `njCnkDirectModelCompile*Size`) ; règles AA1 à AA10 ; AA4 (en-têtes Katana malgré la
    sauvegarde de contexte) relue : prototypes d'en-tête ; 8C1A7AB8 reste `int *` (la preuve
    `def` dit `long *`) ; échantillon 20/20 ; P2.53 à P2.55, P8.90 ([141]).
- Questions ouvertes : type `Attack {s32; f32}` (structures de 8 octets par valeur, ~15
  fonctions) ; `sizeof(TWindowSubEquip)` 0x38 contre des accès jusqu'à +0x82 ;
  `entity_start_move_to` typé `TObjGrass *`.
- **Point fixe** : passe 1, passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 décompilation en échec.
- **Bilan de la phase 40** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 34,7 %, +5 | **34,77 %** ✅ ; **+4** (899) ❌ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 19 317, ≥ 95 %, ≥ 18/20 | **19 295** ❌ (à 22) ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-22 — Phase 41 (speckit `040-units-signatures-13`)

- Lancée après la clôture de la phase 40 ; deux sous-agents (économie), interrompus par la limite
  d'usage puis repris.
- **Intégration** :
  - US1 : +86 fonctions (7 688), 35,37 %, 904 unités (+5 : `areas_8C1A8344` (`TGStream`),
    `unit_8C250170`, `str_TGS_JAPANESE_SFD`, `unit_8C10BEB8`, `str_d_s`) ; partielle
    `str_TItemCondition` (13/15, deux permutations de registres sauvegardés) ; `run_proofs.sh`
    1 018/1 018 ; 8C1A837C et 8C1A8460 « à relire » (constructeur et destructeur de `TGStream`,
    noms `_open`/`_close` gardés) ; P4.40, P5.20 à P5.22, P7.46, P7.47, P8.91 à P8.95 ([142]) ;
  - US2 : arrêté tôt : 19 295 → 19 354 signatures (96,7 %) ; types `Attack`, `ChatOptions`,
    `PlayerTag` ajoutés à la main dans `base.h` (8 octets, sources dans le code) : 14 fonctions à
    structure par valeur ; AB4 (5 `void` suspects → `int`), AB5, AB6 (synthèse jusqu'au point
    fixe, ~50 s de plus par passe), AB7 ; `ssl2_encrypt` retirée ; P2.56, P8.96 ([143]).
- **Point fixe** : passe 1, passe 2 (renommage de 8C0C6634 reporté dans les signatures d'analyse), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 décompilation en échec. La passe 1
  renomme 8C0C6634 `demo_screen_release_textures` (preuve de la nouvelle unité).
- **Bilan de la phase 41** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 35,1 %, +5 | **35,37 %** ✅ ; **+5** (904) ✅ ; 0 contradiction ✅ |
  | SC-002 signatures | ≥ 19 395, ≥ 95 %, ≥ 18/20 | **19 354** ❌ (à 41) ; 20/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 42 (speckit `041-units-globals-11`)

- Lancée après la clôture de la phase 41 ; deux sous-agents, coupés par la limite d'usage puis
  repris. En cours de phase, l'utilisateur a demandé de réduire la consommation : budget de
  80 appels d'outils appliqué aux deux agents ; à partir de la phase 43, un seul sous-agent par
  phase (alternance unités / globales), Sonnet pour le travail mécanique, lecture du seul index
  de [45], plus de lots de signatures.
- **Intégration** :
  - US1 : arrêté au budget : +64 fonctions (7 752), 35,68 %, 906 unités (+2 : `unit_8C1CC0B0`,
    `str_Date_01_08_28_10_56_Revi`) ; partielle `subcommand_handlers_8C1951DC` (14/16) ; trous
    8C0C526C (17/23) et 8C0422CC (11/17) ; fonctions d'angles 16 bits 8C0C52F4..8C0C5658 :
    `and 0xFFFF` que mwshc ne produit pas (autre compilateur ?) ; `functions.csv` donne 74 octets
    à 8C1CC4D4 qui en fait 1 328 ; P7.48, P8.99 à P8.101 ([144]) ;
  - US2 : 4 679 → 4 975 globales (+296, dont les noms proposés par [138], [140], [142]) ;
    94,12 % des accès `DAT_` couverts ; 3 bornes `[?]` de [139] corrigées ; échantillon 18/20.
    L'agent a été coupé pendant son export final, puis a attendu une tâche morte à la reprise :
    je l'ai arrêté, j'ai lancé l'application et l'export finaux (0 échec) et rempli la mesure
    de [145].
- **Point fixe** : passe 1, passe 2 (renommage de 8C01C2B0 reporté dans les signatures d'analyse), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 décompilation en échec. La passe 1
  renomme 8C01C2B0 `texture_cache_garbage_collect`.
- **Bilan de la phase 42** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 35,7 %, +5 | **35,68 %** ❌ ; **+2** (906) ❌ ; 0 contradiction ✅ |
  | SC-002 globales | +200, ≥ 94 %, ≥ 18/20, 0 échec | **+296** ✅ ; **94,1 %** ✅ ; 18/20 ✅ ; 0 échec ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 43 (speckit `042-globals-12`)

- Première phase sous la consigne d'économie : un seul sous-agent, Sonnet, budget de 80 appels.
  Il en a utilisé 26, pour ~98 k jetons (300 à 450 k pour les lots de globales précédents).
- **Intégration** : 4 975 → 5 257 globales (+282) ; 96,45 % des accès `DAT_` couverts (1 601
  jetons restants, 936 adresses) ; 8C334B84 `frontend_mode_table` (35 paires chargement /
  libération), 8C2EEE54 `game_system_clip_x0`. Les 280 autres sont des **noms de position**
  `<premier lecteur>_data_<adresse>`, faits par regroupement mécanique des jetons restants : le
  rôle n'est pas établi et la taille est une borne basse (dit dans la note de chaque ligne).
  Échantillon 17/20 au premier tirage (flottants lus comme `u32`, corrigés sur 44 blocs).
  7 blocs retirés (rejetés par `check_globals`, dont 2 tirés des seuls dumps patchés).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 43** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 globales | +150, ≥ 95 %, ≥ 18/20, budget | **+282** ✅ ; **96,45 %** ✅ ; 17/20 ❌ (corrigé) ; 26/80 appels ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- Suite : phase 44 unités seules (Sonnet, rendement à comparer à Opus) ; phase 45 renommage par
  rôle des 280 noms de position, avant de nouvelles adresses. La séance Flycast reste en attente.

## 2026-10-23 — Phase 44 (speckit `043-units-36`)

- Un sous-agent d'unités sur Sonnet, budget de 80 appels (63 utilisés, ~118 k jetons).
- **Intégration** : +3 fonctions seulement (7 755 : `item_`, `weapon_`, `shield_get_set_bonus_factor`
  de `unit_8C1C85FC`), 35,72 %, 906 unités. Impasses : `is_edit_mode` (deux `rts`),
  `motion_point_table_get_frame` (registres) ; 8C23A0D4, 8C23A114, 8C23FCA0 sans doute compilées
  par un autre compilateur (bibliothèque Sega). Les unités jamais tentées qui restent font toutes
  plus de 2 000 octets ([147]). La passe 1 corrige par les preuves le retour de quatre fonctions
  de bonus d'ensemble (`void` → `f32`).
- **Leçon** : Sonnet rend beaucoup moins qu'Opus sur les unités (+3 fonctions contre +56 à +86
  par phase) ; les unités restent sur Opus avec budget, Sonnet garde les globales.
- **Point fixe** : passe 1 (signatures de bonus corrigées), passe 2 (type `TObjPlayer *` propagé), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 44** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 35,9 %, +3, budget | **35,72 %** ❌ ; **+0** ❌ ; 63/80 appels ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 45 (speckit `044-globals-rename`)

- Un sous-agent Sonnet (17 appels, ~130 k jetons) renomme par rôle les noms de position de [146].
- **Intégration** : 152 des 280 lignes renommées (paramètres et tables de mouvement d'ennemis,
  rectangles de fenêtres, tables indexées, états écrits) ; 128 laissées (vecteurs recopiés en
  local, constantes uniques, tables de bibliothèques, drapeaux sans lecteur) ; types et bornes
  inchangés (des tables de flottants restent typées `u32` : à reprendre) ; échantillon 19/20
  (une table de deux rectangles mélangés, 8C3170CC) ; ma relecture de 6 lignes : cohérente ([148]).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 45** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 renommage | ≥ 150, ≥ 18/20, contrôles, budget | **152** ✅ ; 19/20 ✅ ; contrôles verts ✅ ; 17/80 appels ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 46 (speckit `045-units-38`)

- Un sous-agent d'unités sur Opus, budget de 80 appels (~86 utilisés, ~175 k jetons).
- **Intégration** : +6 fonctions (7 761), 35,84 %, 907 unités (+1 : `unit_8C1C85FC` complétée) ;
  trous 8C0422CC (+2), 8C0C526C (+1), `TEF_LensFlare` partielle (1) ; P7.49 ([149]). Les autres
  trous visés sont les impasses déjà décrites ([140], [142], [144], [147]). `functions.csv` donne
  1 458 octets à 8C1C85FC qui en fait 1 656 (borne Ghidra, comme 8C1CC4D4 en [144]).
- **Décision de l'utilisateur** : le budget bridait trop l'avancement (+6 fonctions contre +56 à
  +86 sans budget) ; « Repasse à l'ancienne limite si ça permet de mieux avancer ». Les phases
  d'unités repartent sans budget d'appels ; les autres économies restent (un agent, index de [45],
  Sonnet pour les globales, plus de lots de signatures).
- **Point fixe** : passe 1 (6 signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 46** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 36,0 %, +2, budget | **35,84 %** ❌ ; **+1** ❌ ; ~86/80 appels ❌ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 47 (speckit `046-globals-13`)

- Un sous-agent Sonnet (~55 appels, ~150 k jetons).
- **Intégration** : 5 257 → 5 337 globales (+80, noms de rôle seulement : moteur de saisie
  `ask_*`, tables clavier, CRC/MD2/TCP, drapeaux du modem, noms de jeu VMU, tables d'ennemis) ;
  31 globales `u32` retypées `f32` (6 par accès flottants, 28 par la valeur dans pso-ram.bin et
  des copies `mov.l`, confiance `probable`) ; 8C3170CC laissée `u32[5]` ; 97,08 % des accès
  `DAT_` (1 318 jetons) ; échantillon 19/20 ([150]).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 47** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 globales | flottants, +80, ≥ 97 %, ≥ 18/20 | **31** ✅ ; **+80** ✅ ; **97,08 %** ✅ ; 19/20 ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-23 — Phase 48 (speckit `047-units-40`)

- Un sous-agent d'unités sur Opus, sans budget d'appels (~245 appels, ~570 k jetons).
- **Intégration** : +43 fonctions (7 804), 36,48 %, 910 unités (+3 : `unit_8C0524FC`
  collisions 19/19, `unit_8C01D8D4` manettes et clavier 11/11, `str_SET` 12/12) ;
  `TEF_LensFlare_render` identique (unité partielle : constructeur) ; échantillon 20/20 ;
  P8.102 à P8.106 ([151]). `functions.csv` sous-estime 8C052AAC (812 octets annoncés, 1 036).
- **Leçon** : sans budget, +43 fonctions contre +6 avec (phase 46) : le budget bridait plus
  qu'il n'économisait par fonction gagnée. Les 11 unités jamais tentées qui restent ont toutes un
  constructeur (impasse [130] § 4.1).
- L'index de [45] dépassait la plage donnée aux agents : `common.txt` le délimite désormais par
  ses titres.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 48** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 36,3 %, +2 | **36,48 %** ✅ ; **+3** (910) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 49 (speckit `048-globals-14`)

- Un sous-agent Sonnet (~57 appels, ~200 k jetons).
- **Intégration** : 5 337 → 5 435 globales (+98, noms de rôle : tables du clavier matériel, DES,
  OID X.509, modem, VMS, CRC-16 du GD-ROM, boss 2, drapeaux `kmi_*` et `ask_*`) ; 47 noms de
  position renommés (dont 23 faibles : `*_zero_const`, `*_zero_vec3`), 81 restent ; 97,51 % des
  accès `DAT_` (1 122 jetons) ; échantillon 18/20 (deux tailles corrigées) ([152]).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 49** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 globales | 40 renommées, +60, ≥ 97,5 %, ≥ 18/20 | **47** ✅ ; **+98** ✅ ; **97,51 %** ✅ ; 18/20 ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 50 (speckit `049-units-42`)

- Un sous-agent d'unités sur Opus, sans budget (~140 appels, ~440 k jetons ; coupé une fois par
  la limite d'usage, repris).
- **Intégration** : +44 fonctions (7 848), 36,98 %, 912 unités (+2 : `TWindowInputNumber` 16/16,
  `TShopEquipmentSellWindow` 9/9) ; partielles `TWindowStatus` (11/12), `TShopItemListWindow`
  (8/9) ; échantillon 20/20 ; P8.107 à P8.111 ([153]).
- **Correction d'une conclusion** : les quatre constructeurs tentés correspondent du premier
  essai, `this` rangé en pile compris. L'impasse des constructeurs de [130] § 4.1 n'est donc pas
  générale ; les 7 unités jamais tentées qui restent (`TShopJudgmentItemWindow`,
  `TWindowFukidasi`, `TCameraModePlayer`, `TDisplayTest`, `TAdVMPlayer`, `TAdStartMenu`,
  `TObjCityMainWarpChallenge_8C264BFC`) redeviennent des cibles, constructeurs compris.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (type `TWindowMenuIconLine *` propagé), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 50** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 36,9 % | **36,98 %** ✅ ; +2 unités ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 51 (speckit `050-globals-15`)

- Un sous-agent Sonnet (~40 appels, ~150 k jetons).
- **Intégration** : 5 435 → 5 801 globales (+366) : 326 reportées des déclarations `@sym` des
  sources prouvées (surtout les pointeurs `T…_name` vers le nom de classe, positions et couleurs
  en `f32[N]`) ; 119 adresses tombent dans une globale existante et ne sont pas ajoutées ; +40 par
  le code (drapeaux du modem, ASK, `kmi_*`, éditeur de lumière) ; 98,0 % des accès `DAT_`
  (903 jetons) ; échantillon 20/20 ; ma relecture de 5 lignes : cohérente ([154]).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 51** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 globales | 40 reportées, +40, ≥ 97,8 %, ≥ 18/20 | **326** ✅ ; **+40** ✅ ; **98,0 %** ✅ ; 20/20 ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 52 (speckit `051-units-44`)

- Un sous-agent d'unités sur Opus, sans budget (~165 appels, ~520 k jetons ; coupé une fois par
  la limite d'usage, repris).
- **Intégration** : +65 fonctions (7 913), 37,76 %, 916 unités (+4 : `TShopJudgmentItemWindow`
  15/15, `TAdStartMenu` 21/21 avec le trou `start_menu` voisin 5/5, `TAdVMPlayer` 14/14,
  `TDisplayTest` 10/10 dont un constructeur de 1 460 octets) ; tous les constructeurs du premier
  essai ; échantillon 20/20 ; P8.112 à P8.115 ([155]). Contradiction « unité hors unité » sur
  8C1CA7A4 à l'intégration : résorbée par la passe 1 (le trou fondu dans l'unité). Hypothèses de
  données non comparées : positions de `TAdStartMenu` (8C334AC0..8C334AF0), table de textures de
  `TDisplayTest`. Restent jamais tentées : `TCameraModePlayer`, `TObjCityMainWarpChallenge_8C264BFC`,
  `TWindowFukidasi`.
- **Point fixe** : passe 1 (trou fondu, signatures de preuve), passe 2 (trois types de champs de `TAdStartMenu`), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 52** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 37,4 %, +2 | **37,76 %** ✅ ; **+4** (916) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 53 (speckit `052-globals-16`)

- Un sous-agent Sonnet (54 appels, ~110 k jetons).
- **Intégration** : 5 801 → 5 899 globales (+98 : 11 tableaux des sources prouvées bornés par la
  voisine, 87 par le code dont `door_plate_colors`, `window_frame_uv_table`,
  `photon_magic_square_colors`) ; 98,32 % des accès `DAT_` (759 jetons, limite 767) ;
  échantillon 19/20 ; 21 noms `*_const_*` ne disent que la fonction lectrice ([156]).
- **Rendement décroissant** : un lot de globales rapporte désormais moins d'un demi-point et des
  noms plus faibles ; les unités passent en priorité (+0,5 à +0,8 point d'octets par phase).
- **Point fixe** : passe 1 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 53** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 globales | +60, ≥ 98,3 %, ≥ 18/20 | **+98** ✅ ; **98,32 %** ✅ ; 19/20 ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 1 passe ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 54 (speckit `053-units-46`)

- Un sous-agent d'unités sur Opus, sans budget (~210 appels, ~570 k jetons).
- **Intégration** : +72 fonctions (7 985), 38,50 %, 919 unités (+3 : `TObjCityMainWarpChallenge`
  20/20, `TCameraModePlayer` 24/24, `TEF_LensFlare` complétée par sa création 8C09FFE4, impasse
  d'avant la phase 50 levée du premier essai) ; `TWindowFukidasi` partielle 27/32 ; plus aucune
  unité jamais tentée (1 183 unités : 919 complètes, 264 partielles) ; P8.116 à P8.118 ([157]).
  Restent en impasse : constructeur de `TObjPlayerEnding` (6 octets), `TWindowStatus::draw_polygon`,
  `TShopItemListWindow::update_cursor_info`, 5 fonctions de `TWindowFukidasi` (`mov r15,r6` dans
  le délai du `jsr`, cf. [45] § 9).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (note de champ de `TCameraModePlayer`), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 54** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 38,3 %, +2 | **38,50 %** ✅ ; **+3** (919) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-24 — Phase 55 (speckit `054-units-48`)

- Un sous-agent d'unités sur Opus, sans budget (~170 appels, ~420 k jetons ; coupé une fois par
  la limite d'usage, repris).
- **Intégration** : +67 fonctions (8 052), 38,93 %, 922 unités (+3 partielles complétées :
  `TWindowSubTechnique` 15/15, `TWindowReturnCity` 15/15, `TWindowSubEquip` 33/33) ;
  `TWindowMessageLog` 25/39 ; P8.119 (recette locale `opt_common_subs off`, cause inconnue, à
  relire), P8.120, P8.121 ([158]).
- Les manques des plus grosses partielles sont tous des impasses déjà tentées ; le gain vient
  des fonctions jamais tentées dans les partielles. Pistes : fin de `TWindowMessageLog`
  (8C226234..8C226D14), `TObjNpcBase` (14 fonctions, 3 352 octets).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 55** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 38,9 %, 3 complétées | **38,93 %** ✅ ; **+3** (922) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-25 — Phase 56 (speckit `055-units-50`)

- Un sous-agent d'unités sur Opus, sans budget (~215 appels, ~500 k jetons ; coupé une fois par
  la limite d'usage, repris).
- **Intégration** : +40 fonctions (8 092), 39,30 %, 922 unités (aucune partielle complétée) ;
  `TObjNpcBase` 49/50, `TWindowMessageLog` 38/39, `TObjEneRe2Flower_EffSmoke` 14/15 (chaque
  dernière fonction en impasse de registres) ; `TStaffRoll` 11/11 (fichier source distinct,
  prouvé par la base de la réserve de chaînes, P8.122) ; `TWindowSubSymbolChatPartsSet` +4 du
  premier essai ; P8.122, P8.123 ([159]).
- **Recensement** : fonctions des partielles jamais tentées (absentes de toute source et des
  docs 138 à 158) : 4 528 fonctions, 869 ko ; les plus grosses sont des machines à états de 1 300
  à 4 600 octets ; 17 partielles n'ont que des manques jamais tentés.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 56** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 39,3 %, 2 complétées | **39,30 %** ✅ (sans marge) ; **0** ❌ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-25 — Phase 57 (speckit `056-units-52`)

- Un sous-agent d'unités sur Opus, sans budget (~180 appels, ~480 k jetons).
- **Intégration** : +55 fonctions (8 147), 39,78 %, 925 unités (+3 : `TWindowSubSymbolChatPartsSet`
  13/13, `TWindowSubSymbolChatParts` 20/20, `TObjEneMe1Canadin_EffDischarge` 22/22) ;
  `TBoss3VoloptMonitor` 15/17 (deux impasses de registres, 9 et 27 formes) ; P8.124 à P8.129,
  P8.32 enrichi ([160]). Pistes : `TWindowSubShortMail`, `TWindowSubMag`, `TOKurage`.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 57** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 39,7 %, 2 complétées | **39,78 %** ✅ ; **+3** (925) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-26 — Phase 58 (speckit `057-units-54`)

- Un sous-agent d'unités sur Opus, sans budget (~150 appels, ~415 k jetons ; coupé une fois par
  la limite d'usage hebdomadaire, repris).
- **Intégration** : +49 fonctions (8 196), 40,35 %, 928 unités (+3 : `TWindowSubShortMail` 16/16,
  `TWindowSubMag` 14/14, `TTecSlicer` 19/19 avec `TSlicerHistory` et `HitList`) ; `TOKurage` 10/11
  (`TOKurage_create` en impasse de registres, 6 formes) ; P8.130 à P8.134, P8.112 enrichi ([161]).
  Pistes : `TItemMagSub`, `TOHangceilingCave01Base`, `TBoss2Mine`, `TBoss3VoloptP01`,
  `TWindowSubSymbolChat`, `TObjEneBm3Fly`.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (pointeur typé dans `TWindowMenuIconLine_add_mail_item`), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 58** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 40,2 %, 2 complétées | **40,35 %** ✅ ; **+3** (928) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-26 — Phase 59 (speckit `058-units-56`)

- Un sous-agent d'unités sur Opus, sans budget (~196 appels, ~490 k jetons).
- **Intégration** : +72 fonctions (8 268), 41,00 %, 930 unités (+2 : `TItemMagSub` 23/23,
  `TOHangceilingCave01Base` 32/32 avec ses trois filles) ; `TBoss2Mine` 38/40 (`init` et
  `state_explode` en impasse d'ordonnancement et de registres) ; `TBoss3VoloptP01` 13/25 ;
  P8.135 à P8.137 ([162]). Pistes : `TWindowSubSymbolChat`, `TObjEneBm3Fly`, reste de
  `TBoss3VoloptP01`.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (champ `TItemMagGrowEff` +0x28 typé `TItemMagSub *`), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 59** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 40,8 %, 2 complétées | **41,00 %** ✅ ; **+2** (930) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-26 — Phase 60 (speckit `059-units-58`)

- Un sous-agent d'unités sur Opus, sans budget (mis en pause à la demande de l'utilisateur à
  91 % d'usage, repris à 18 h ; ~770 k jetons).
- **Intégration** : +52 fonctions (8 320), 41,89 %, 931 unités (+1 : `TObjEneBm3Fly` 26/26) ;
  `TWindowSubSymbolChat` 25/26 (8C1D2760 en impasse, 12 formes) ; `TBoss3VoloptP01` 15/25
  (constructeurs en impasse d'ordonnancement) ; `TWindowDuelResult` : deux fonctions en impasse ;
  P8.138 à P8.140, P8.137 enrichi ([163]).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (note de `TObjEnemy` drop_rt_index suivant le nouveau nom de paramètre), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 60** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 41,5 %, 2 complétées | **41,89 %** ✅ ; **+1** (931) ❌ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-26 — Phase 61 (speckit `060-units-60`)

- Un sous-agent d'unités sur Opus, sans budget (~260 appels, ~525 k jetons).
- **Intégration** : +44 fonctions (8 364), 42,55 %, 938 unités (+7 : `TBoss3VoloptP01` 25/25
  dont les deux constructeurs en impasse en phase 60, `TTecProjectileBase` 13/13 (fichier passé
  de mars à r3ide), `TAdLoginPassword` 12/12 dont l'impasse de la phase 29, `TAdBack`,
  `TPhotonMagicSquare`, `TFontSmallTask`, `TTecTargetPointBase`) ; aucune nouvelle impasse ;
  P8.141 à P8.146 ([164]). Pistes : `TFootprint`, `TWindowActionPalette`, `TOHealGeneral`,
  `TEffStarLight2D`, `TCameraModeDemo`.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 61** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 42,3 %, 2 complétées | **42,55 %** ✅ ; **+7** (938) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-27 — Phase 62 (speckit `061-units-62`)

- Un sous-agent d'unités sur Opus, sans budget (coupé une fois par la limite de session, repris ;
  ~430 k jetons).
- **Intégration** : +40 fonctions (8 404), 43,02 %, 942 unités (+4 : `TFootprint` 8/8,
  `TWindowActionPalette` 8/8, `TCameraModeDemo` 10/10, `TButterfly` 9/9) ; `TOHealGeneral` 12/13
  et `TEffStarLight2D` 10/11 (impasses : `extu.w` d'une constante, couleurs relues) ; P8.147 à
  P8.150 ([165]). Champ +0xF8 du joueur : image de mouvement (l'export suggérait +0x13C).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 62** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 43,0 %, 3 complétées | **43,02 %** ✅ ; **+4** (942) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-27 — Phase 63 (speckit `062-units-64`)

- Un sous-agent d'unités sur Opus, sans budget (~230 appels, ~510 k jetons).
- **Intégration** : +28 fonctions (8 432), 43,56 %, 945 unités (+3 : `TeneFakeTecThunderEff` 7/7,
  `TTecZondeEff` 7/7, `TObjContainerIdo` 10/10) ; `TWindowFukidasi` 29/32 et `TObjCamera` 11/12
  (trois impasses de registres, dont le « `this` en dernier » de docs/45 §9) ; P8.151 à P8.156
  ([166]). Écart à la consigne : 32 combinaisons d'indices générées d'un coup pour les
  constructeurs de `TTecZondeEff`. Hypothèses à confirmer : `QuadTexEx` de 0x40 octets ; nom
  `udp_socket_registry` (8C2ED920) probablement faux (tables de la caméra à l'intérieur).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 63** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 43,5 %, 3 complétées | **43,56 %** ✅ ; **+3** (945) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-27 — Phase 64 (speckit `063-units-66`)

- Un sous-agent d'unités sur Opus, sans budget (~200 appels, ~550 k jetons) ; consigne des six
  formes respectée (aucune génération en masse).
- **Intégration** : +45 fonctions (8 477), 44,06 %, 948 unités (+3 : `TWindowSubQuestBoardSelect`
  12/12, `TObjEneDarkGunCenter` 15/15, `TOBoss4Bird` 16/16 avec Tower et Rock) ;
  `TWindowSubCustomSelect` 10/11 et `TObjDFHorming` 13/14 (impasses de registres) ; P8.157 à
  P8.162, P8.28 et P4.24 enrichis ([167]).
- **Point fixe** : passe 1 (signatures de preuve), passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 64** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 44,0 %, 3 complétées | **44,06 %** ✅ ; **+3** (948) ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-27 — Phase 65 (speckit `064-units-68`)

- Un sous-agent d'unités sur Opus, sans budget (coupé une fois par une surcharge serveur 529 et
  une fois par la limite de session, repris ; ~475 k jetons).
- **Intégration** : +52 fonctions (8 529), 44,60 %, 952 unités (+4 : `TObjHMS_EZRope_Player`
  11/11, `TShopEquipmentListWindow` 12/12, `TShopArmorListWindow` 13/13, `TShopItemListWindow`
  9/9 dont l'impasse de docs/153 levée par P8.165) ; `TObjCityAirCar_Car` 12/13 et
  `TWindowSubStatus` 11/12 (impasses de registres) ; P8.163 à P8.167 ([168]).
- **Recensement** : 127 partielles à manques jamais tentés, 766 246 octets ([168] §4).
  `TOTrapAncient01` et `TObjEneBeast` attendent la déclaration de leurs bases.
- **À vérifier** : la preuve de `status_window_draw_number` (8C087800) met les flottants en tête
  du prototype, contrairement à `signatures.csv`.
- **Point fixe** : passe 1 (signatures de preuve), passe 2 (note de `TWindowMenuIconLine_add_item_data_with_number` suivant le nouvel appelant), passe 3 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 65** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 44,5 %, 3 complétées, recensement | **44,60 %** ✅ ; **+4** (952) ✅ ; recensement ✅ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
- La séance Flycast reste en attente.

## 2026-10-30 — Phase 66 (speckit `065-units-70`)

- Un sous-agent d'unités sur Opus, sans budget (coupé une fois par la limite de session, repris ;
  ~655 k jetons).
- **Intégration** : +62 fonctions (8 591), 45,11 %, 954 unités (+2 : `TOTrapAncient01` 14/14 avec
  les bases `TObjAction` et `TOTrap`, `TOMonitorMachine01` 9/9 dont l'impasse de docs/118 levée par
  P8.168) ; partielles avancées : `TOVS2Wall01` 37/38, `TWindowShortListCtrl` 12/13,
  `TWindowSubStatusDisp` 15/18, `TObjEneBeast` 15/17, `TObjEneDimedian` 15/18, `TObjEneShark` 7/17 ;
  P8.168 à P8.172 ([169]). P8.168 retenté sans effet sur huit anciennes impasses.
- **Point fixe** : passe 1 d'abord en échec (`check_types` : 3 erreurs) : `tools/proof_signatures.py` ne voyait pas `this` lu à travers une macro sans paramètre (`#define PL (((PartsView *)this)->list)`) et retirait `this` de trois méthodes de `TWindowSubStatusDisp` ; outil corrigé (trois `TODoor*_init_lock_params` passent aussi à `lus=1`, conforme au binaire), passe 1 relancée, passe 2 sans changement de `symbols/` ; 0 contradiction ; 0 échec.
- **Bilan de la phase 66** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 45,1 %, 3 complétées | **45,11 %** ✅ ; **+2** (954) ❌ ; 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes (après correction de l'outil) ; 0 échec |
- La séance Flycast reste en attente.

## 2026-11-27 — Reprise sur une nouvelle machine (phase 67 pas encore lancée)

L'environnement a été réinstallé. La phase 67 (speckit `066-units-72`, T002 à T004) n'est pas
commencée : aucune unité n'a été touchée et `symbols/` est encore celui de la clôture de la phase 66.

- **Outils tiers dans `tools/external/`** (ignoré par git, non redistribuable ; commit `0625e98b`).
  Ce dossier remplace `../misc` et `../pso-solo-enhancement`, et les valeurs par défaut des scripts
  y pointent. Contenu, avec la provenance :
  - `codewarrior-dc/` : mwshc 2.4 et `Runtime_DC`, tirés de Kochise/dreamcast-docs @58027aeb.
    Les sha1 sont ceux de docs/11.
  - `wibo/wibo` : 1.2.0 x86_64.
  - `dc-gcc-cw/` : `DC-GCC-CW.tar.gz` de l'item archive.org `dc-gcc-cw.tar`. `x/CodeWarrior/`
    fournit mwshc R3 et le greffon IDE pour `@compiler r3ide`.
  - `llvm-mingw/` : 20260922 msvcrt, pour construire `build/cw_plugin_host`.
  - `dc-re-ghidra/` : github.com/iamsh4/dc-re-ghidra @8811ec7.
  - `pso-gc/` : github.com/zeroz41/pso-decomp @78e3e9d5b, la dernière disposition `src/pso/` à plat.
    Les commits plus récents cassent `tools/pso_gc_match.py`. Avec celui-ci, `pso_gc_match.py`
    régénère `symbols/method-names.csv` à l'identique.
  - `katana-sdk-r10.1/` : 207 bibliothèques, via `tools/fetch_katana_libs.py`.
  - `katana-sdk-r10.1-include/` : les en-têtes.
  - `disc/IVES_PSOV2_US_R2.cdi` : Ives Edition 4.0, 2015.
  - `pso-solo-enhancement/` contient :
    - `dumps`, un lien vers `../pso-v2-solo-playground/dumps` ;
    - `newserv`, picdc/newserv @293ca325, construit dans `build/local`. Le commit ed65da2e de
      docs/08 est introuvable sur GitHub.
    - `cdi-work/stage1-extract/tdata02.iso`, extrait du CDI : session 2, secteurs de 2336 octets,
      données à +8, base ISO 9660 LBA 105000.
- **Machine** : Ghidra 12.2 dans `/opt/ghidra` (au lieu de 12.1.2), OpenJDK 27,
  `sh-elf-binutils` installé.
- **Vérifié** :
  - `build/baserom.bin` est reconstruit avec le sha1 3a017973 attendu (docs/01).
  - `tools/run_proofs.sh` passe avec les trois compilateurs : 1086/1086, 0 échec.
- **Entrées incomplètes** :
  - Seuls 13 des 23 dumps sont présents. Les absents cités par des notes de `symbols/` :
    - `pso-ram-nol-dead-6x4E.bin` (191 valeurs) ;
    - `inv-T0.bin` (110) ;
    - `pso-ram-nol-dead-plain.bin` (2) ;
    - `pso-ram-nol-dead-plain-patched-no-anim.bin` (1).
  - Le CDI n'est pas l'édition du disque de référence. Le code est identique (0 différence
    inexpliquée), mais :
    - le sha1 de `DP_ADDRESS.JPN` vaut 98044c47 au lieu de bfbbd559 ;
    - les LBA sont décalés de 31 secteurs ;
    - `ITEMPMT` et `BATTLEPARAMENTRY` diffèrent, donc les sha1 de docs/15 ne correspondent pas.
  - L'utilisateur cherche les dumps manquants.
- **Palliatif `PSO_LOCAL_INPUTS=1`** : avec cette variable, `check_globals.py` transforme en
  avertissements les notes qui citent un dump absent et les relations `item_pmt`/`item_mag_edit`
  qui ne correspondent pas au disque local. Ne jamais la définir pour une passe de référence.
- **Reconstruction d'essai** (`PSO_LOCAL_INPUTS=1 tools/rebuild.sh`) :
  - échec en fin de passe : `ExportDecomp: 19998 decompiled, 11 failed` (vers 8C12E96C, 8C12EC88,
    8C38D0B0, 8C397AF8, entre autres) ;
  - `symbols/` diverge fortement : `class-fields.csv` ~1 250 lignes, `classes.csv` ~300,
    `class-hierarchy.csv` ~270, `field-names.csv` ~180, `types/classes.h` ~180.
  - Causes possibles, non tranchées :
    - les 10 dumps absents, que `find_classes`, `memory_map` et `class_layouts` lisent ;
    - Ghidra 12.2 au lieu de 12.1.2, ou Java 27 ;
    - la version de dc-re-ghidra.
  - Ces sorties ont été annulées (`git checkout -- symbols build README.md`), pas commitées.
- **Perdu** : `build/agents/common.txt`, la consigne commune des sous-agents d'unités. `build/` est
  local et ne contient plus de dossier `agents/`. Il faut la réécrire avant de lancer T002, à partir
  de `specs/066-units-72/`, docs/45 (motifs P8.xxx) et les bilans docs/168 et docs/169.
- **Pour reprendre** :
  1. Une fois les dumps retrouvés, les placer dans `../pso-v2-solo-playground/dumps`.
  2. Relancer `tools/rebuild.sh` sans `PSO_LOCAL_INPUTS`. Le résultat attendu : `symbols/` sans
     changement par rapport à `3716d25a` et 0 échec de décompilation.
  3. Si les 11 échecs persistent alors que les 23 dumps sont présents, la cause est Ghidra 12.2 :
     installer 12.1.2 et pointer `GHIDRA=` dessus.
  4. Lancer ensuite la phase 67. L'usage disponible a augmenté : on peut prévoir plusieurs
     sous-agents d'unités en parallèle, sur des fichiers disjoints et avec des plages P8.xxx
     séparées. L'intégration de `proofs.csv` et des docs reste faite par l'agent principal.
  5. `docs/00`, `docs/11` et `docs/50` parlent encore de `../misc` ; il faut les mettre à jour.

## 2026-11-27 — Dumps versionnés, travail de la phase 67 récupéré

Ces commits viennent de l'ancienne machine, rebasés sur l'entrée précédente. Ils corrigent trois
points de celle-ci.

- **Dumps** : les 23 dumps et `pso-v2-vt15-context.txt` sont versionnés dans `dumps/`. Ce sont
  des copies identiques (sha1 vérifiés) de ceux de l'ancienne machine. Les outils qui lisent les
  dumps les cherchent maintenant dans ce dossier par défaut, à la place de
  `tools/external/pso-solo-enhancement/dumps`. Les quatre dumps absents cités par `symbols/` sont
  donc disponibles. `PSO_LOCAL_INPUTS` ne sert plus qu'à l'écart du disque local.
  - `make_baserom.py` redonne un `build/baserom.bin` identique, avec le sha1 3a017973.
- **Phase 67** : elle avait été lancée sur l'ancienne machine (`3716d25a`).
  - Le travail du sous-agent d'unités, arrêté le 2026-10-30, est commité tel quel, sans
    relecture, sans passe ni intégration de `proofs.csv` et `symbols/`. Il contient :
    - `TObjEneShark` 16/17, `TObjEneDimedian` 17/18, `TObjEneBeast` 16/17 ;
    - l'unité `TOTrap` 65/68, avec `TOTrap.cpp`, `pl_model_pool.cpp`, `TObjLoadGmPlNjReq.cpp`,
      `TObjCMLoadAfsTextureReq.cpp`, `TObjAfsLoad.cpp` et `TObjCMLoadPlDataReq.cpp` ;
    - le point d'étape de `docs/170-units-64.md`.
  - Son rapport final manque. Les patterns qu'il aurait versés dans docs/45 sont à vérifier.
- **Consigne commune** : la consigne des sous-agents est versionnée dans `docs/agents/common.txt`,
  où les chemins ne dépendent plus de la machine.
- **Méthode de travail** : `CLAUDE.md` contient le point de reprise, la mise en place, la boucle
  de phase et les décisions de l'utilisateur. Auparavant, tout cela n'était que dans la mémoire
  locale de l'agent.

## 2026-11-27 — Phase 67 : entrées de référence, Ghidra 12.1.2, quatre sous-agents, clôture

- **Disque de référence** : c'est le CDI de l'**Enhancement Pack**, `~/disques/IVES_PSOV2_US_R2_EP/`.
  Le CDI de `tools/external/disc/` était l'édition simple, d'où l'écart d'`ITEMPMT` et de
  `BATTLEPARAMENTRY`.
  - La piste `tdata02.iso` en est extraite (session 2, secteurs de 2 336 octets, données à +8). Son
    sha256 vaut `f4b5377c…5a064`, celui de `symbols/image-sources.md`.
  - `decode_disc_image.py` redonne `DP_ADDRESS.JPN` bfbbd559, `dp_address.dec` cf11fa9e et
    `disc-image.bin` 4beee732.
  - L'ancienne piste est gardée sous `cdi-work/stage1-extract/tdata02.ives-plain.iso`, et
    `tools/external/disc/IVES_PSOV2_US_R2_EP.cdi` est un lien vers le CDI de `~/disques`.
  - Avec les 23 dumps de `dumps/`, `check_globals` passe sans `PSO_LOCAL_INPUTS` (0 erreur, 0
    avertissement). La variable ne sert plus.
- **`tools/data_tables.py`** lisait encore les dumps de
  `tools/external/pso-solo-enhancement/dumps` (13 dumps du playground) : 154 notes de
  `data-tables.csv` passaient à « 13/13 dumps ». Il lit maintenant `dumps/`.
- **Ghidra 12.2 est une régression pour ce projet** :
  - Le paquet de la machine est une recompilation Linux (`extra-v3`, GCC 16, `x86-64-v3`).
  - Avec lui, comme avec la release officielle 12.2 (sha256 vérifié), le décompilateur natif meurt
    sur 11 fonctions flottantes (`Decompiler process died`) : `angles_to_quaternion` et `_zxy`,
    `u32_bits_to_float`, `area_map_reset_view`, `TNpcPlayer_snap_to_leader`, `sqrtf`, `frexpf`,
    `_in_modfs`, `_in_logs`, `njChangeGlobal`, `njPointCameraInterest`.
  - Les deux builds donnent le même `build/decomp` : la cause est la version, pas la recompilation.
  - La 12.2 change aussi la structuration (`if`/`else` inversés : 365 fichiers, ~54 000 lignes) et
    les bornes de 8 fonctions.
  - La release officielle **12.1.2** (sha256 `b62e81a0…cf99d`), installée dans
    `tools/external/ghidra-12.1.2-official/`, redonne 0 échec, 20 009 fonctions décompilées et
    `functions.csv` inchangé. Java 27 lui convient.
  - `tools/rebuild.sh` prend désormais cette 12.1.2 par défaut si elle est présente, et prévient si
    la version n'est pas 12.1.2.
- **Unités** : relecture de `ddf7e3ee` (61 fonctions, toutes identiques), puis quatre sous-agents
  d'unités en parallèle (Opus, sans budget), chacun dans un worktree git, sur 55 partielles
  disjointes. Détail en [170](170-units-64.md).
  - +13 fonctions et 10 unités complétées par les lots : 864 k jetons, 539 appels, 21 minutes en
    parallèle.
  - P8.173 et P8.174 écrits par l'agent principal, chacun avec une contre-épreuve refaite ; P8.175,
    P8.190, P8.191, P8.205, P8.220 à P8.223 versés par les lots ; P8.168 et P8.174 complétés. Les
    quatre copies de docs/45 ont été fusionnées à la main.
  - Enseignement : le plug-in R3 lève des impasses antérieures à son arrivée.
- **Intégration** : 19 fichiers de `tests/mwshc/units`, +74 lignes en fin de `proofs.csv`,
  relecture de 6 fonctions tirées (graine 11) conformes.
- **Point fixe** (Ghidra 12.1.2) : passe 1, puis passe 2 sans changement de `symbols/`
  (`ab9f66a8`) ; 0 contradiction ; 0 échec.
- **Bilan de la phase 67** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 45,6 %, ≥ 2 complétées, preuves vertes | **45,72 %** ✅ ; **+10** (964) ✅ ; 1 092 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
- La séance Flycast (T003) reste en attente.

## 2026-11-27 — Phase 68 (speckit `067-units-74`) lancée

- 141 des 233 partielles n'ont aucun fichier d'unité (908 Ko de manques). Six sous-agents d'unités
  en parallèle (Opus, sans budget), un worktree git chacun, sur les 36 plus petites (543 fonctions
  manquantes, ~71 Ko), en `r3ide` par défaut. `TOMineIcon01..04` écartés (impasse documentée).

## 2026-11-27 — Phase 68 : clôture

- **Six sous-agents d'unités en parallèle** (Opus, sans budget, un worktree chacun) sur 36 partielles
  sans fichier d'unité : **+498 fonctions** et **18 unités complétées**, 42 patterns nouveaux
  (P8.235 à P8.313). Usage : 2 978 k jetons, 1 450 appels, 48 minutes en parallèle, soit ~6 k
  jetons par fonction (contre ~66 k pour les impasses de la phase 67). Détail en [171](171-units-65.md).
- **US2** : P8.166 porte la règle commune de l'ordre des paramètres (P8.166, P8.173, P8.205,
  P8.223).
- **Intégration** : 35 fichiers neufs de `tests/mwshc/units`, +498 lignes en fin de `proofs.csv`,
  six copies de docs/45 fusionnées (conflits d'index et de sections, tous additifs), relecture de
  8 fonctions tirées (graine 11) conformes. Suite complète : 1 127 fichiers, 0 échec.
- **`tools/translation_units.py` corrigé** : les fichiers `@unit-partial` étaient invisibles, et
  leurs fonctions pouvaient être absorbées par une unité `@unit` voisine (`TItemWpnScythe` avait
  pris cinq fonctions de `TItemProUnit`). Voir [171](171-units-65.md).
- **Point fixe** (Ghidra 12.1.2) : passes 1 et 2, correction de l'outil, puis passes 3 et 4 sans
  changement de `symbols/` (`e405c4fa`) ; 0 contradiction ; 0 échec.
- **Bilan de la phase 68** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 46,0 %, ≥ 5 complétées, preuves vertes | **48,89 %** ✅ ; **+18** (982) ✅ ; 1 127 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes après la correction de l'outil (4 en tout) ; 0 échec |
  | SC-003 usage | relevé par sous-agent | ✅ [171](171-units-65.md) « Usage » |
- La séance Flycast (T004) reste en attente.
- Suite : un essai de recherche locale de variantes (`tools/permute.py`, règles et LLM local) sur
  les quasi-correspondances, à la demande de l'utilisateur.
- **Ménage de `tools/external/`** (2,1 Go) : supprimés le CDI de l'édition simple (copie identique
  dans `~/disques/IVES_PSOV2_US_R2/`) et son README, l'ancienne piste `tdata02.ives-plain.iso`
  et la release officielle de Ghidra 12.2. `disc/` ne contient plus que des liens vers le CDI EP
  et son README.
- **Essai de `tools/permute.py`** (22 quasi-correspondances des phases 67 et 68, 3 000 variantes
  chacune, environ 30 s par fonction) :
  - 3 MATCH :
    - 8C140128 `find_afs_index` (2 octets) : une déclaration déplacée, sans pragma ;
    - 8C17BAE0 `update_equipped` (5 octets) : avec `#pragma opt_common_subs off` ;
    - 8C095BD4 `can_attack_target` (24 octets) : avec `#pragma opt_propagation off`.
  - 3 rapprochements : 8C1957F4 de 3 à 1 octet, 8C175144 de 29 à 20, 8C23D98C de 65 à 15.
  - **Test des pragmas** : autour de la fonction seule, tout le fichier correspond. En tête du
    fichier, `TItemProUnit.cpp` tombe à 10/12 (constructeur, `validate`) et
    `TObjEneMe1CanadinLeader.cpp` à 3/7. Le réglage ne vaut donc pas pour le fichier : ces deux
    correspondances restent des observations. Décision de l'utilisateur : intégrer 8C140128 en
    phase 69, consigner les deux autres dans docs/45 sans `@addr`.
  - Le LLM local (mistral-small 24B par Ollama, RTX 5070 Ti) a été écarté sans mesure complète :
    ~30 s par appel de quatre variantes, contre ~100 variantes par seconde avec les règles.

## 2026-11-27 — Phase 69 (speckit `068-units-76`) lancée

- `find_afs_index` 8C140128 intégré (forme de `tools/permute.py`, P8.325) ; les deux correspondances
  à pragma consignées en P8.326 (observé, non prouvé).
- Six sous-agents d'unités en parallèle sur les 36 partielles sans fichier suivantes (~133 Ko, 936
  fonctions manquantes). Chacun peut lancer `tools/permute.py` sur ses quasi-correspondances.

## 2026-11-28 — Phase 69 : clôture

- **Six sous-agents d'unités en parallèle** sur 36 partielles sans fichier d'unité (~133 Ko) :
  **+711 fonctions** et **13 unités complétées**, 40 patterns nouveaux (P8.330 à P8.409). Usage :
  3 543 k jetons, 1 758 appels, 50 minutes en parallèle, soit ~5,0 k jetons par fonction. Détail en
  [172](172-units-66.md).
- **`tools/permute.py` dans les lots** : 28 appels, 4 correspondances intégrées, toutes sans
  pragma. Deux d'entre elles ont d'abord été trouvées avec un pragma, puis réécrites en source
  ordinaire (lot 3) : méthode versée dans P8.326.
- **US2** (agent principal) : 21 quasi-correspondances, 0 MATCH, 3 rapprochements. En reprise,
  l'outil semble épuisé sur ces impasses.
- **Intégration** : 34 fichiers neufs, +712 lignes en fin de `proofs.csv` (avec 8C140128), six copies
  de docs/45 fusionnées, relecture de 8 fonctions tirées (graine 11) conformes. Suite complète :
  1 161 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passes 1 et 2, puis passe 3 identique (`d78e8fb1`) ; 0
  contradiction ; 0 échec.
- **Bilan de la phase 69** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 51,0 %, ≥ 8 complétées, preuves vertes | **53,48 %** ✅ ; **+13** (995) ✅ ; 1 161 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-003 usage | relevé par sous-agent, rendement de permute.py | ✅ [172](172-units-66.md) |
- Restent 72 partielles sans fichier d'unité (712 Ko) et 130 partielles avec fichier (114 Ko). La
  séance Flycast (T004) reste en attente.

## 2026-11-28 — Phase 70 (speckit `069-units-78`) lancée

- Six sous-agents d'unités en parallèle sur 22 partielles sans fichier (~120 Ko, 672 fonctions
  manquantes), trois ou quatre unités par lot, dont `TItemLoad` et `TOAttackableCol`.

## 2026-11-28 — Phase 70 : clôture

- **Six sous-agents d'unités** sur 22 partielles sans fichier (~120 Ko), arrêtés ensemble par la
  limite d'usage de cinq heures de la session, puis repris par message sans perte : **+464
  fonctions**, **2 unités complétées** (`TLightCnkEasy`, `TObjContainerBase`), 45 patterns nouveaux
  (P8.420 à P8.497). Usage relevé après la reprise : ≥ 2 968 k jetons, ≥ 885 appels. Détail en
  [173](173-units-67.md).
- **`tools/permute.py` dans les lots** : 4 correspondances intégrées sans pragma, 6 observations à
  pragma non intégrées (P8.326).
- **Intégration** : 20 fichiers neufs, +464 lignes en fin de `proofs.csv`, six copies de docs/45
  fusionnées, relecture de 6 fonctions tirées (graine 11) conformes. Suite complète : 1 181
  fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`d5c7d668`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 70** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 57,0 %, ≥ 6 complétées, preuves vertes | **56,32 %** ❌ (de peu) ; **+2** (997) ❌ ; 1 181 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé par sous-agent | ✅ partiel : après la reprise seulement |
- Cause des écarts : des unités deux fois plus grosses qu'en phase 69, qui ne se complètent plus en
  une séance. Leçon pour la phase 71 : moins d'unités par lot, et finir d'abord les partielles
  ouvertes par la phase 70 (18 unités, dont plusieurs à 2 ou 3 fonctions près).

## 2026-11-28 — Phase 71 (speckit `070-units-80`) lancée

- Six lots mixtes : chacun reprend trois des 18 partielles ouvertes par la phase 70, puis une unité
  neuve (342 fonctions manquantes, ~97 Ko). `TChallenge` et la clé de P8.425 au lot 4.

## 2026-11-28 — Phase 71 : clôture

- **Six sous-agents d'unités**, lots mixtes (trois reprises de la phase 70 et une unité neuve par
  lot) : **+215 fonctions**, **4 unités complétées** (`TBoss4Uro`, `TObjCMMainMenu`, `TSetManager`,
  `TLobbyGoal`), 52 patterns nouveaux (P8.510 à P8.596). Usage : 2 618 k jetons, ~12 k par fonction
  (deux fois la phase 70) : les reprises coûtent cher, les unités neuves rapportent. La limite
  d'usage a de nouveau été atteinte en fin de phase. Détail en [174](174-units-68.md).
- **Clé de P8.425** : réduite à 13 octets d'écart (P8.557), pas encore levée.
- **Intégration** : 6 fichiers neufs, 15 modifiés, +215 lignes en fin de `proofs.csv`, six copies
  de docs/45 fusionnées sans conflit, relecture de 5 fonctions tirées (graine 11) conformes. Suite
  complète : 1 187 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`f494efbf`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 71** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 59,0 %, ≥ 6 complétées, preuves vertes | **58,68 %** ❌ (de peu) ; **+4** (1 001) ❌ ; 1 187 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé par sous-agent | ✅ [174](174-units-68.md) |
- Leçon : l'utilisateur demande moins de sous-agents. La phase 72 passe à trois lots, avec deux
  unités neuves par lot d'abord.

## 2026-11-28 — Phase 72 (speckit `071-units-82`) lancée

- **Trois** sous-agents d'unités au lieu de six, pour mesurer l'effet sur l'usage. Chaque lot
  commence deux unités neuves (~7 Ko de manques chacune), puis reprend deux partielles de la
  phase 71 à une à trois fonctions de la fin.

## 2026-11-28 — Phase 72 : clôture

- **Trois sous-agents d'unités** au lieu de six : **+233 fonctions** dans six unités neuves
  (`TObjCMAssignMenu` 39/42, `TRaderMapCore` 34/36, `TItemWeapon` 52/58, `TObjEneDubchik` 20/28,
  `TObjTombstone` 81/90, `TBoss4Type2` 54/60), aucune complète ; 23 patterns nouveaux (P8.600 à
  P8.644). Les reprises de la phase 71 n'ont rien donné. Détail en [175](175-units-69.md).
- **Usage** : 1 672 k jetons (7,2 k par fonction, contre 12,2 k en phase 71), 46 minutes comme six
  lots, limite d'usage non atteinte.
- **Intégration** : 6 fichiers neufs, +233 lignes en fin de `proofs.csv`, trois copies de docs/45
  fusionnées sans conflit, relecture de 5 fonctions (graine 11) conformes. Suite complète : 1 193
  fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`8987718b`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 72** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 60,0 %, ≥ 3 complétées, preuves vertes | **60,19 %** ✅ ; **0** ❌ ; 1 193 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-003 usage | comparé aux six lots | ✅ [175](175-units-69.md) |

## 2026-11-28 — Phase 73 (speckit `072-units-84`) lancée

- Trois lots : chacun finit les deux unités neuves qu'il a ouvertes en phase 72, puis commence une
  unité neuve (`TObjEneNanoDrago`, `TWindowKeyBoardBase`, `TOMine`).

## 2026-11-28 — Phase 73 : clôture

- **Quatre sous-agents d'unités** (le 4ᵉ ajouté en cours de phase) : **+171 fonctions**, deux unités
  complètes (`TRaderMapCore` 36/36, `TParticleAttract` 26/26) ; 29 patterns nouveaux (P8.660 à
  P8.723). Les unités neuves rapportent 19 à 48 fonctions chacune ; les reprises de la phase 72, 11
  en tout. Détail en [176](176-units-70.md).
- **Usage** : 1 883 k jetons (11,0 k par fonction), 38 minutes, limite d'usage non atteinte.
- **Intégration** : 5 fichiers neufs et 5 modifiés, +170 lignes en fin de `proofs.csv`, quatre
  copies de docs/45 fusionnées sans conflit, relecture de 5 fonctions (graine 11) conformes, aucun
  pragma. Suite complète : 1 198 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`c55536bb`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 73** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 61,5 %, ≥ 3 complétées, preuves vertes | **62,17 %** ✅ ; **2** ❌ ; 1 198 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [176](176-units-70.md) |

## 2026-11-28 — Phase 74 (speckit `073-units-86`) lancée

- Quatre lots : chacun finit d'abord ses unités presque complètes de la phase 73 (effort borné),
  puis commence deux unités neuves (`TObjEneMoja`, `TObjGrass` ; `TObjEnePanarms`, `TObjEneSaver` ;
  `TObjEneRe7Berura`, `TBoss4Type1` ; `TObjEneBm5Wolf`, `TObjEneBalClawClaw`).

## 2026-11-28 — Phase 74 : clôture

- **Quatre sous-agents d'unités** : **+215 fonctions**, aucune unité complète. Huit unités neuves
  menées à 56 à 87 % (`TObjEneMoja` 25/32, `TObjGrass` 29/36, `TObjEnePanarms` 38/47,
  `TObjEneSaver` 25/39, `TObjEneRe7Berura` 36/42, `TBoss4Type1` 42/52, `TObjEneBm5Wolf` 23/41,
  `TObjEneBalClawClaw` 37/57) ; les reprises à effort borné, 5 fonctions. 24 patterns nouveaux
  (P8.740 à P8.804). Détail en [177](177-units-71.md).
- **Usage** : 1 623 k jetons (7,5 k par fonction), 44 minutes, limite d'usage non atteinte.
- **Intégration** : 8 fichiers neufs, +215 lignes en fin de `proofs.csv`, quatre copies de docs/45
  fusionnées sans conflit, relecture de 5 fonctions (graine 11) conformes. Pragmas d'inlining
  seulement (`TBoss4Type1`, `TObjEneRe7Berura`). Suite complète : 1 206 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`545f8b42`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 74** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 63,5 %, ≥ 3 complétées, preuves vertes | **63,94 %** ✅ ; **0** ❌ ; 1 206 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [177](177-units-71.md) |

- **Arrêt** : l'utilisateur demande d'arrêter à la fin de cette phase. La phase 75 n'est pas lancée.

## 2026-11-29 — Phase 75 (speckit `074-units-88`) lancée

- Reprise demandée par l'utilisateur. Quatre lots : chacun finit les deux unités neuves qu'il a
  ouvertes en phase 74 ; les lots 1 à 3 commencent en plus une unité neuve (`TItemMag`,
  `TObjEnePanBARA`, `TBoss3VoloptP02`).

## 2026-11-29 — Phase 75 : clôture

- **Quatre sous-agents d'unités** : **+138 fonctions**, aucune unité complète. Reprises de la
  phase 74 : +64 (`TObjEneMoja` 31/32, `TObjEneSaver` 38/39, `TObjEnePanarms` 45/47,
  `TObjEneRe7Berura` 40/42, `TObjGrass` 34/36, `TBoss4Type1` 44/52, `TObjEneBm5Wolf` 32/41,
  `TObjEneBalClawClaw` 51/57) ; unités neuves : +78 (`TBoss3VoloptP02` 35/42, `TItemMag` 34/55,
  `TObjEnePanBARA` 17/56). 34 patterns nouveaux (P8.820 à P8.885). Détail en [178](178-units-72.md).
- **Usage** : 1 938 k jetons (14,0 k par fonction), 40 minutes, limite d'usage non atteinte. Les
  reprises coûtent ~20 k par fonction, les unités neuves ~5 à 7 k.
- **Intégration** : 3 fichiers neufs, +138 lignes en fin de `proofs.csv`, quatre copies de docs/45
  fusionnées sans conflit, relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining
  seulement. Suite complète : 1 209 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`bfd3ac35`) ; 0 contradiction ;
  0 échec.
- **Bilan de la phase 75** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 65,0 %, ≥ 3 complétées, preuves vertes | **66,05 %** ✅ ; **0** ❌ ; 1 209 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [178](178-units-72.md) |

## 2026-11-29 — Phase 76 (speckit `075-units-90`) lancée

- Quatre lots, deux unités neuves chacun (`TPlyItem`, `TQuestVmDownLoadServer` ;
  `TObjEneSlimeOne`, `TObjEneMe1Canadin` ; `TBoss3VoloptCore`, `TNpcPlayer` ;
  `TObjEneMe3Shinowa`, `TPlayerBattleCtrl`), avec deux reprises courtes (`TObjEnePanarms`,
  `TObjEneRe7Berura`).

## 2026-11-29 — Phase 76 : clôture

- **Quatre sous-agents d'unités** : **+335 fonctions**, aucune unité complète. Huit unités neuves
  menées à 34 à 94 % (`TObjEneSlimeOne` 74/79, `TObjEneMe3Shinowa` 72/78, `TPlyItem` 53/57,
  `TPlayerBattleCtrl` 53/72, `TQuestVmDownLoadServer` 51/70, `TBoss3VoloptCore` 48/67,
  `TNpcPlayer` 32/67, `TObjEneMe1Canadin` 23/56) ; reprises courtes : `TObjEnePanarms` 46/47,
  `TObjEneRe7Berura` inchangée. 31 patterns nouveaux (P8.900 à P8.966). Détail en
  [179](179-units-73.md).
- **Usage** : 2 027 k jetons (6,1 k par fonction), 41 minutes, limite d'usage non atteinte.
- **Intégration** : 8 fichiers neufs, +335 lignes en fin de `proofs.csv`, docs/45 fusionné par
  union, relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining seulement. Suite
  complète : 1 217 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`2ffa682b`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 76** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 67,5 %, ≥ 1 complétée, preuves vertes | **68,48 %** ✅ ; **0** ❌ ; 1 217 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [179](179-units-73.md) |

## 2026-11-29 — Phase 77 (speckit `076-units-92`) lancée

- Quatre lots. Chacun ouvre un fichier d'unité pour une grosse unité sans fichier propre
  (`TBoss4Type3`, `TObjEneRe4Bit`, `TObjEneBm3FlyNest`, `TProtocol`), puis poursuit une unité de
  la phase 76 (`TQuestVmDownLoadServer`, `TObjEneMe1Canadin`, `TBoss3VoloptCore`,
  `TPlayerBattleCtrl`).

## 2026-11-29 — Phase 77 : clôture

- **Quatre sous-agents d'unités** : **+384 fonctions**, aucune unité complète. Grosses unités
  ouvertes : `TObjEneBm3FlyNest` 141/144, `TBoss4Type3` 105/109, `TProtocol` 97/103,
  `TObjEneRe4Bit` 83/84 (+344) ; suites de la phase 76 : +40. 39 patterns nouveaux (P8.980 à
  P8.1050). Détail en [180](180-units-74.md).
- **Usage** : 2 167 k jetons (5,6 k par fonction), 46 minutes, limite d'usage non atteinte.
- **Intégration** : 4 fichiers neufs, +384 lignes en fin de `proofs.csv`, docs/45 fusionné par
  union, relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining seulement. Suite
  complète : 1 221 fichiers, 0 échec.
- **Outil** : `tools/proof_signatures.py` mettait en chaîne le `#n` de `v##n` ; `check_types`
  échouait sur deux méthodes de `TObjEneRe4Bit`. Corrigé, passes relancées.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`9785e05d`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 77** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 70,0 %, preuves vertes | **71,41 %** ✅ ; 1 221 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes (après correction de l'outil) ; 0 échec |
  | SC-003 usage | relevé | ✅ [180](180-units-74.md) |

## 2026-11-29 — Phase 78 (speckit `077-units-94`) lancée

- Quatre lots, une grosse unité sans fichier propre chacun, petites fonctions d'abord :
  `TObjPlayer`, `TObjWarpBoss_8C1E7C88`, `TWindowDD`, `TLobby` puis `TObjAction_8C043774`.

## 2026-11-29 — Phase 78 : clôture

- **Quatre sous-agents d'unités** : **+548 fonctions**, aucune unité complète. `TObjPlayer`
  269/419 (+202), `TObjWarpBoss_8C1E7C88` 225/283 (+159), `TLobby` 77/108 (+70),
  `TWindowDD` 68/92 (+60), `TObjAction_8C043774` 58/92 (+57). 24 patterns nouveaux (P8.1060 à
  P8.1126). Détail en [181](181-units-75.md).
- **Usage** : 1 828 k jetons (3,3 k par fonction), 36 minutes, limite d'usage non atteinte.
- **Intégration** : 5 fichiers neufs, +548 lignes en fin de `proofs.csv`, docs/45 fusionné par
  union, relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining seulement. Suite
  complète : 1 226 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`38c46c89`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 78** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 73,0 %, preuves vertes | **73,91 %** ✅ ; 1 226 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [181](181-units-75.md) |

## 2026-11-29 — Phase 79 (speckit `078-units-96`) lancée

- **Cinq lots** (l'utilisateur : « on a de la marge »). Deux grosses unités neuves (`TBoss1Dragon`,
  `TBoss2DeRolLe`) et les suites des unités de la phase 78 (`TObjPlayer` ; `TObjWarpBoss_8C1E7C88`
  et `TWindowDD` ; `TLobby` et `TObjAction_8C043774`), fonctions jamais tentées seulement.

## 2026-11-29 — Phase 79 : clôture

- **Cinq sous-agents d'unités** : **+239 fonctions**, aucune unité complète. Unités neuves :
  `TBoss1Dragon` 71/104 (+53), `TBoss2DeRolLe` 76/96 (+60). Suites : `TObjPlayer` 325/419 (+56,
  dont 4 `near` levées), `TObjWarpBoss_8C1E7C88` 255/283 et `TWindowDD` 69/92 (+31), `TLobby`
  98/108 et `TObjAction_8C043774` 76/92 (+39). 35 patterns nouveaux (P8.1140 à P8.1228). Détail
  en [182](182-units-76.md).
- **Usage** : 2 114 k jetons (8,8 k par fonction), 34 minutes, limite d'usage non atteinte à cinq
  lots.
- **Intégration** : 2 fichiers neufs, +239 lignes en fin de `proofs.csv`, docs/45 fusionné par
  union (ajouts seulement, lot 2 vérifié), relecture de 5 fonctions (graine 11) conformes,
  pragmas d'inlining seulement. Suite complète : 1 228 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`beffbee4`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 79** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 76,0 %, preuves vertes | **76,13 %** ✅ ; 1 228 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-003 usage | relevé, limite à cinq lots | ✅ [182](182-units-76.md) ; limite non atteinte |

## 2026-11-29 — Phase 80 (speckit `079-units-98`) lancée

- Cinq lots sur les unités ouvertes qui gardent le plus de fonctions de moins de 300 octets
  jamais tentées : `TQuestThread` + `TScene` ; `TObjEnePanBARA` + `TItemMag` ;
  `TWindowSubAreaMapDisp` + `TObjAreaWarpEnding` + `TWindowSubItem` ; `TObjPlayer` ;
  `TNpcPlayer` + `TLockOnCursor` + `TWindowHelpItem` + `text_8C04BF50` (neuve).

## 2026-11-29 — Phase 80 : clôture

- **Cinq sous-agents d'unités** : **+239 fonctions**, **trois unités complètes**
  (`TWindowSubAreaMapDisp`, `TObjAreaWarpEnding`, `text_8C04BF50`), les premières depuis la phase
  73. `TWindowSubItem` 27/28, `TScene` 39/41, `TItemMag` 51/55, `TObjPlayer` 366/419. 46 patterns
  nouveaux (P8.1240 à P8.1326). Détail en [183](183-units-77.md).
- **Usage** : 2 113 k jetons (8,8 k par fonction), 45 minutes, limite d'usage non atteinte.
- **Intégration** : 1 fichier neuf, +239 lignes en fin de `proofs.csv`, docs/45 fusionné par
  union, relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining seulement (dont
  `push`/`pop` autour d'`inline_depth`). Suite complète : 1 229 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`ab4f58fa`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 80** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 77,0 %, ≥ 1 complétée, preuves vertes | **78,21 %** ✅ ; **3** ✅ ; 1 229 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [183](183-units-77.md) |

## 2026-11-29 — Phase 81 (speckit `080-units-100`) lancée

- Cinq lots, plusieurs unités ouvertes par lot (2 à 8), choisies par le nombre de fonctions de
  moins de 300 octets jamais tentées ; deux petites unités neuves (`symbol_chat`,
  `action_palette`). Objectif : finir des unités.

## 2026-11-29 — Hitachi SHC téléchargé (accord de l'utilisateur)

- **Accord** : l'utilisateur autorise le téléchargement de SHC pour les îlots hors de portée de
  mwshc (`access_ppp_tcp`, `dricas_auth`, `hitachi_libc`, `shc_misc_*`, ~1 100 fonctions).
- **Provenance** : release `compilers` de `github.com/decompme/compilers` (archives utilisées par
  decomp.me), 11 versions, dans `tools/external/shc/` (hors dépôt, un répertoire par version,
  archives dans `archives/`). Extraction sans chemin absolu ni `..`. Le script `rof2elf.py`
  (gist tiers) n'est pas téléchargé.
- **sha256** (identiques aux sommes affichées par GitHub, sauf 5.1r11 qui n'en affiche pas) :

  | Archive | sha256 |
  |---|---|
  | shc-v5.0r10.tar.gz | `1932570b2f751c26b18e5c7f3a7f9ab453aa05a13d1c06787e60fba7711d0016` |
  | shc-v5.0r26.tar.gz | `a065c9b6bfe60af986c72c2d863b0b067fe839605b1131460ff786a8e0badc0d` |
  | shc-v5.0r28.tar.gz | `27eebe4e3938b7a5e3b5f6d921501d1ec0eed862f2f7743f9ff1032fc2ec5789` |
  | shc-v5.0r31.tar.gz | `1b67fce972207f3c72c72e1fd85db0371a5ef504f886a618079b25f1889e936b` |
  | shc-v5.0r32.tar.gz | `21f26227e48a2c9325f0aaf954e569b29db8db1dd1174aff32623017d713fdf5` |
  | shc-v5.1r01.tar.gz | `d42a0ff0f7c43bd19319cbc926cfb5b96f76827d6aafb995857b60b76c863cc0` |
  | shc-v5.1r03.tar.gz | `a5c41c4b9499c7593d141ee99fcbb9bf3519dbb803cdec9f22318b84b19a06ea` |
  | shc-v5.1r04.tar.gz | `277065890128db57816d40a968d510c6a7f9e3c97929d75fd45226755eebb34d` |
  | shc-v5.1r08.tar.gz | `2bcc5598a71a429d5e79ae12c9f69adee8950051da2db74c87769144fb80b814` |
  | shc-v5.1r11.tar.gz | `5fda932494434e31dd8b50754ba7b76c4bd1fb32a0e7c595b2f0d67ecaa5de39` (non publiée) |
  | shc-v5.1r13.tar.gz | `0da9982adc576171d93ceeeedff15c946fc570b0473e39b388e18d9e4ee1427a` |

- **Essai** : `shc.exe` 5.1r13 tourne sous `wibo` (variables `SHC_LIB`, `SHC_INC`, `SHC_TMP`),
  sans licence. Il écrit un objet SYSROF (pas ELF). `-listfile=f.lis -show=object` donne le code
  machine en hexadécimal par fonction : base d'un comparateur sans conversion d'objet.
- **Suite** : une phase dédiée (outil de comparaison, choix de la version et des options sur les
  fonctions des îlots que les bibliothèques du SDK nomment déjà, docs/45 P1.11).

## 2026-11-29 — Phase 81 : clôture

- **Cinq sous-agents d'unités** : **+108 fonctions**, **quatre unités complètes**
  (`areas_8C1630BC`, `TObjAction_8C012008`, `TWindowChat`, `symbol_chat`). 42 patterns nouveaux
  (P8.1340 à P8.1425). Détail en [184](184-units-78.md).
- **Usage** : 2 127 k jetons (19,7 k par fonction, le double de la phase 80), 51 minutes, limite
  d'usage non atteinte. Le gisement mwshc des petites fonctions s'épuise.
- **Intégration** : 2 fichiers neufs, +108 lignes en fin de `proofs.csv` (26 anciennes preuves
  de `TPlyOnCountOver` absentes de `proofs.csv` laissées à part), docs/45 fusionné par union,
  relecture de 5 fonctions (graine 11) conformes, pragmas d'inlining seulement. Suite complète :
  1 231 fichiers, 0 échec.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`47a4d867`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 81** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 79,0 %, ≥ 2 complétées, preuves vertes | **79,72 %** ✅ ; **4** ✅ ; 1 231 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-003 usage | relevé | ✅ [184](184-units-78.md) |

## 2026-11-29 — Phase 82 (speckit `081-shc-1`) lancée

- **Lot 1 : SHC.** Outillage (`tools/shc.sh`, `// @compiler shc-…` dans `tools/run_proofs.sh`,
  conversion SYSROF vers ELF par les outils Hitachi ou comparaison par listing), puis choix de la
  version et des options sur les fonctions des îlots déjà nommées par les bibliothèques du SDK.
- **Lots 2 à 4 : mwshc**, grosses fonctions jamais tentées des unités ouvertes (`TBoss1Dragon`,
  `TBoss2DeRolLe`, `TObjPlayer`, `TNpcPlayer`…) : plus d'octets par fonction.

## 2026-11-29 — Phase 82 : clôture

- **SHC en place** (lot 1) : `tools/shc.sh`, `// @compiler shc-VERSION`, fichiers `.c` dans
  `tests/mwshc/shc/`, comparaison par listing `-show=object` dans `tools/mw_compare.py` (pas
  d'ELF possible). **32 fonctions d'îlots prouvées** (libc, module vsync des démons PPP/TCP).
  Version **5.1r13** (5.1r03 à 5.1r13 identiques), `-cpu=sh4 -endian=little -fpu=single`.
- **Grosses fonctions mwshc** (lots 2 à 5) : +44 fonctions, ~28 Ko (`TBoss1Dragon` 84/104,
  `TObjPlayer` 379/419, `TLobby` 105/108…). 48 patterns nouveaux (P8.1460 à P8.1523, P9.1 à
  P9.8). Détail en [185](185-units-79.md).
- **Usage** : 1 958 k jetons, 42 minutes, limite d'usage non atteinte.
- **Outil** : `tools/proof_signatures.py` prenait 28 des 45 minutes d'une passe ; comptes d'appels
  lus en une fois, 9,5 secondes, sortie identique.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`b55f32f2`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 82** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 80,5 %, preuves vertes | **81,20 %** ✅ ; 1 236 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 SHC | ≥ 10 fonctions d'îlots, version et options | ✅ 32 ; 5.1r13, `-fpu=single` |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [185](185-units-79.md) |

## 2026-11-29 — Phase 83 (speckit `082-shc-2`) lancée

- **Quatre lots** (l'utilisateur : « on repasse à 4 agents après cette phase »), tous SHC :
  `hitachi_libc` + `scif` + `shc_misc_*` ; `access_ppp_tcp` (deux moitiés) ; `dricas_auth`.

## 2026-11-29 — Phase 83 : clôture

- **Quatre sous-agents SHC** : **+238 fonctions** (+234 dans `proofs.csv`, 4 SCIF absentes de
  `functions.csv`) : `access_ppp_tcp` 152/644, `dricas_auth` 48/298, `hitachi_libc` 42/116,
  `shc_misc_8C23C698` 24/26. Options : `-fpu=single`, plus `-size` pour la pile PPP/TCP et
  `-macsave=0` pour les objets qui multiplient. 43 patterns nouveaux (P9.20 à P9.88). Détail en
  [186](186-units-80.md).
- **Usage** : 1 708 k jetons (7,2 k par fonction), 37 minutes, limite d'usage non atteinte.
- **Outil** : `parse_shc_listing` de `tools/mw_compare.py` lit les valeurs des directives `.DATA`
  dans l'opérande (colonne de code tronquée).
- **Mesure** : inchangée (81,20 %). `tools/coverage.py` exclut les îlots tiers par définition ;
  les preuves SHC n'y comptent pas. Couverture des îlots SHC, à part : 266/1 153 fonctions,
  10,7 % des octets.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`e3db9684`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur. Une passe dure de nouveau ~18 minutes.
- **Bilan de la phase 83** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 unités | ≥ 83,0 %, preuves vertes | **81,20 %** ❌ (la mesure exclut les îlots SHC) ; 1 273 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 SHC | ≥ 300 fonctions, ≥ 1 unité SHC complète | **238** ❌ ; objets complets mais aucune unité ❌ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [186](186-units-80.md) |

## 2026-11-29 — Phase 84 (speckit `083-mix-1`) lancée

- **Décisions de l'utilisateur** : « mélange 2 SHC + 2 mwshc » ; mesure SHC en colonnes à part
  dans `tools/coverage.py` (`shc_matched`, `shc_matched_bytes_pct` : 267/1 153, 10,89 %), sans
  changer `matched_bytes_pct`.
- Lots : pile PPP/TCP (objets restants), `dricas_auth`, `TBoss1Dragon` + `TBoss2DeRolLe`,
  `TObjPlayer` + `TLobby` + `TObjAction`.

## 2026-11-30 — Phase 84 : clôture

- **Quatre sous-agents** : **+75 fonctions**. SHC : pile PPP/TCP +38 (pppfsm, ppppap, tcphdr,
  `mdm_scif_hw`, mdmDDAL_), `dricas_auth` +22 (SHA-1, RSA complets). mwshc : +15 grosses
  fonctions, ~12,5 Ko. 34 patterns nouveaux (P9.100 à P9.125, P8.1540 à P8.1568). Détail en
  [187](187-units-81.md).
- **Usage** : 1 798 k jetons (24,0 k par fonction), 41 minutes, limite d'usage non atteinte.
- **Découverte** (P9.112) : dix membres R10.1 de `ppp.elf.lib` et `mdmapi.elf.lib` ont le texte
  de l'image, aux relocations près.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`544b404a`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 84** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 82,0 %, preuves vertes | **81,81 %** ❌ ; 1 284 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 20 % des octets | **14,80 %** ❌ (contre 10,89 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [187](187-units-81.md) |

## 2026-11-30 — Phase 85 (speckit `084-mix-2`) lancée

- Même partage (choix de l'utilisateur) : deux lots SHC (objets PPP restants guidés par les
  membres R10.1 identiques, P9.112 ; partie ASK de la première moitié), deux lots mwshc
  (`TBoss1Dragon` ; `TObjPlayer`, `TObjAction`, `TNpcPlayer`).

## 2026-11-30 — Phase 85 : clôture

- **Quatre sous-agents** : **+109 fonctions**. mwshc : +26 grosses fonctions, ~28 Ko
  (`TBoss1Dragon` 96/104, `TNpcPlayer` 56/67). SHC : +83 (slhc complet, ppplcp, pppipcp, ASK).
  61 patterns nouveaux (P9.140 à P9.166, P8.1580 à P8.1607). Détail en [188](188-units-82.md).
- **Usage** : 1 669 k jetons (15,3 k par fonction), 35 minutes, limite d'usage non atteinte.
- **Outil** : `parse_shc_listing` lit `.DATAB.B/W/L` (bourrage des structures initialisées).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`64763858`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 85** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 82,3 %, preuves vertes | **83,07 %** ✅ ; 1 291 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 20 % des octets | **19,50 %** ❌ (contre 14,80 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [188](188-units-82.md) |

## 2026-11-30 — Phase 86 (speckit `085-mix-3`) lancée

- Même partage : SHC (objets PPP restants `pppcon`, `pppchap`, `ppp`… ; ntInf et ASK) ; mwshc
  (`TBoss1Dragon` + `TBoss2DeRolLe` ; `TObjPlayer` + `TObjAction` + `TNpcPlayer`).

## 2026-11-30 — Phase 86 : clôture

- **Quatre sous-agents**, interrompus par la limite d'usage de cinq heures puis repris par
  `SendMessage` (travail intact) : **+64 fonctions**. mwshc : +8 grosses fonctions, ~17 Ko
  (`TBoss2DeRolLe` 89/96, `TBoss1Dragon` 98/104, `TNpcPlayer` 57/67). SHC : +56 (ntInf 4.03
  44/63, `pppchap`, `pppcon`, ASK). 27 patterns nouveaux. Détail en [189](189-units-83.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`70619ca8`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 86** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 84,0 %, preuves vertes | **83,78 %** ❌ ; 1 296 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 24 % des octets | **22,73 %** ❌ (contre 19,50 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [189](189-units-83.md) ; limite d'usage atteinte |

## 2026-11-30 — Phase 87 (speckit `086-mix-4`) lancée

- Même partage. Leviers visés : les 5 vrais écarts de `pppchap` et `pppcon` (14 `near` décalées
  par un pool derrière), `change_state` de `TObjEnePanBARA` (13 fonctions derrière).

## 2026-11-30 — Phase 87 : clôture

- **Quatre sous-agents** : **+59 fonctions**. mwshc : +30, ~21,6 Ko ; levier `change_state` levé
  (P8.1680, PanBARA 39 → 54/56). SHC : +29 (`ppp` 7/10, `mdmAPI_` 12/18, grands entiers de
  `dricas_auth`) ; impasses `pppchap`/`pppcon` non levées. 29 patterns nouveaux. Détail en
  [190](190-units-84.md).
- **Usage** : 1 693 k jetons, 40 minutes, limite d'usage non atteinte.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`53f63624`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 87** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 84,5 %, preuves vertes | **84,73 %** ✅ ; 1 305 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 26 % des octets | **24,36 %** ❌ (contre 22,73 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [190](190-units-84.md) |

## 2026-11-30 — Phase 88 (speckit `087-mix-5`) lancée

- Même partage : SHC (pile PPP restante et ASK ; libc `_fmtin`/`_fmtout` et `dricas_auth`) ;
  mwshc (six unités ennemies et fenêtres ; `TWindowDD` `build_text_*` et fins d'unités).

## 2026-11-30 — Phase 88 : clôture

- **Quatre sous-agents** : **+66 fonctions**, une unité complète (`TWindowBase`). mwshc : +23,
  ~11,8 Ko. SHC : +43 (`pk_drv`, SCIF B, `pppapi`, `_fmtout`/`_fmtin`). 28 patterns nouveaux.
  Détail en [191](191-units-85.md).
- **Usage** : 1 754 k jetons, 48 minutes, limite d'usage non atteinte.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`10e72811`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 88** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 85,3 %, preuves vertes | **85,33 %** ✅ ; 1 311 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 27 % des octets | **26,65 %** ❌ (contre 24,36 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [191](191-units-85.md) |

## 2026-11-30 — Phase 89 (speckit `088-mix-6`) lancée

- Même partage : SHC (ASK et `ppp_open_sub` ; magasin racine de `dricas_auth` et libc) ; mwshc
  (ennemis et curseur ; fenêtres, `TItemMag`, `TObjWarpBoss`, fins de boss).

## 2026-12-02 — Phase 89 : clôture

- **Quatre sous-agents**, trois interrompus par la limite d'usage puis repris par `SendMessage` ;
  la machine a redémarré entre-temps (brouillon vidé, worktrees intacts). **+42 fonctions** :
  mwshc +19 (~17,5 Ko : Shinowa 77/78, DarkGunner 32/34, `TItemMag` 53/55, `TObjWarpBoss`
  267/283) ; SHC +23 (magasin racine de `dricas_auth`, ASK). 22 patterns nouveaux. Détail en
  [192](192-units-86.md).
- **Outils** : les scripts d'intégration sont versés dans `tools/unit_census.py` et
  `tools/missing_proofs.py` (le brouillon ne survit pas à un redémarrage).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`9ad38149`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 89** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 86,0 %, preuves vertes | **86,07 %** ✅ ; 1 315 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 29 % des octets | **28,00 %** ❌ (contre 26,65 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [192](192-units-86.md) ; limite d'usage atteinte |

## 2026-12-02 — Phase 90 (speckit `089-mix-7`) lancée

- Même partage : SHC (ASK ; `dricas_auth` et libc) ; mwshc (ennemis et curseur ; fenêtres et
  fins d'unités).

## 2026-12-02 — Phase 90 : clôture

- **Quatre sous-agents** : **+34 fonctions**, une unité complète (`TObjEneRe2Flower`). mwshc +6
  (~6,2 Ko) ; SHC +28 (ASK +17, libc +11). 31 patterns nouveaux. Détail en [193](193-units-87.md).
- **Usage** : 1 588 k jetons (46,7 k par fonction), 36 minutes, limite d'usage non atteinte. Le
  rendement baisse nettement : impasses de registres en mwshc (P8.1805), variables gardées en
  pile en SHC (P9.346).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`ef5a71f9`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 90** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 86,6 %, preuves vertes | **86,33 %** ❌ ; 1 324 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 30 % des octets | **29,67 %** ❌ (contre 28,00 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [193](193-units-87.md) |

## 2026-12-03 — Phase 91 (speckit `090-target-1`) lancée

- **Choix de l'utilisateur** après la baisse de rendement : « continuer, ciblé ». Seulement des
  fonctions jamais tentées, sans reprise d'impasses : libc guidée par les membres identiques du
  SDK ; ASK non tenté ; 193 fonctions mwshc de plus de 200 octets jamais tentées ni citées
  (~99 Ko, 114 unités), en deux listes.

## 2026-12-03 — Phase 91 : clôture

- **Quatre sous-agents** : **+32 fonctions**, une unité complète (`TPhotonGolla`). mwshc +23
  (~11,9 Ko) ; SHC +9 (libc +2, ASK +7). 26 patterns nouveaux. Détail en [194](194-units-88.md).
- **Usage** : 1 439 k jetons (45,0 k par fonction), 39 minutes, limite d'usage non atteinte. Le
  ciblage ne relève pas le rendement. Le recensement ne filtrait que docs/180 à docs/193 :
  plusieurs fonctions « jamais tentées » l'avaient été avant.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`5f7c420c`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 91** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 86,8 %, preuves vertes | **86,92 %** ✅ ; 1 330 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 31 % des octets | **30,52 %** ❌ (contre 29,67 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [194](194-units-88.md) |

## 2026-12-03 — Phase 92 (speckit `091-target-2`) lancée

- Toujours « ciblé ». **Recensement strict** : est tentée toute fonction dont l'adresse figure
  dans `tests/mwshc/`. Jeu : 571 fonctions non prouvées, dont 534 tentées et 37 jamais tentées
  (19,5 Ko). Îlots SHC jamais tentés : `dricas_auth` 129, `access_ppp_tcp` 96, libc 15.
- Lots : `dricas_auth` ; `access_ppp_tcp` et libc ; deux listes mwshc de 37 fonctions.

## 2026-12-03 — Phase 92 : clôture

- **Quatre sous-agents** : **+46 fonctions**, une unité complète (`TWindowSubItem`). mwshc +15
  (~4,4 Ko) ; SHC +31 (`dricas_auth` +15, `access_ppp_tcp` +13, `sg_dpldr` +3). 25 patterns
  nouveaux. Détail en [195](195-units-89.md).
- **Usage** : ~1,8 M jetons (~39 k par fonction), 36 minutes, limite d'usage non atteinte.
- **Intégration** : `gap_8C26B124.cpp` créé par deux lots, fusionné ; `ntLDBrowser` hors unité.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`e5226bd6`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 92** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,2 %, preuves vertes | **87,19 %** ❌ (à 0,01 point) ; 1 345 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 31,5 % des octets | **31,93 %** ✅ (contre 30,52 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [195](195-units-89.md) |

- **Réserve mwshc jamais tentée épuisée** : la suite côté jeu demande de reprendre des `near`
  (choix à faire par l'utilisateur).

## 2026-12-03 — Phase 93 (speckit `092-target-3`) lancée

- Toujours « ciblé », recensement strict. Lots : `dricas_auth` (96 restantes) ; `access_ppp_tcp`
  (82) et libc ; `TObjAction_receive_player_attack` ; `TWindowSubComCard_run_task` et
  `word_select_data_load`.

## 2026-12-03 — Phase 93 : clôture

- **Quatre sous-agents** : **+32 fonctions**. mwshc +2 (~5,7 Ko : `TWindowSubComCard::run_task`,
  `word_select_data_load`) ; SHC +30 (`dricas_auth` +24, `access_ppp_tcp` +6).
  `receive_player_attack` reste `near` à 28 octets (correspond sous `opt_lifetimes off`, non
  retenu). 21 patterns nouveaux. Détail en [196](196-units-90.md).
- **Usage** : ~2,9 M jetons (~91 k par fonction), 31 minutes ; les lots SHC coûtent ~1,2 M chacun.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`9f2bd9aa`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 93** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,4 %, preuves vertes | **87,41 %** ✅ ; 1 352 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 33 % des octets | **33,70 %** ✅ (contre 31,93 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [196](196-units-90.md) |

- **Fin du mode « ciblé » côté jeu** : plus aucune fonction jamais tentée hors impasses
  déclarées. Choix demandé à l'utilisateur pour la suite.

## 2026-12-03 — Phase 94 (speckit `093-near-1`) lancée

- **Choix de l'utilisateur** après la phase 93 : « reprendre les near proches ». Lots 3 et 4 :
  54 `near` du jeu à 32 octets d'écart au plus (~25,8 Ko), répartis par fichier d'unité. Lots 1
  et 2 : reste SHC jamais tenté (`dricas_auth` 62 ; `access_ppp_tcp` 66 et libc).

## 2026-12-03 — Phase 94 : clôture

- **Quatre sous-agents** : **+30 fonctions**. mwshc : 13 `near` levées sur 54 (~4,8 Ko) ; SHC +17
  (candidats ASK +15, X.509 +2). 21 patterns nouveaux. Détail en [197](197-units-91.md).
- **Usage** : ~4,6 M jetons estimés (~150 k par fonction), 28 minutes. Lot 3 arrêté après son
  rapport (surveillance déjà close) ; diff relu à la main.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`25798d6a`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 94** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,8 %, preuves vertes | **87,62 %** ❌ ; 1 354 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 35 % des octets | **34,78 %** ❌ (contre 33,70 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [197](197-units-91.md) |

## 2026-12-03 — Phase 95 (speckit `094-unblock-1`) lancée

- **Choix de l'utilisateur** après la phase 94 (coût par fonction quadruplé) : « déblocages
  ciblés ». Trois lots : `dricas_auth` (`asn1_time_to_seconds`, îlot SSL 2, `ssl_bn_divmod`) ;
  ASK (`ask_match_affix_table`, `ask_seg_first_candidate`, `ask_score_rule_attached`) ; sept
  `near` mwshc non reprises en phase 94.

## 2026-12-03 — Phase 95 : clôture

- **Trois sous-agents** : **+25 fonctions**. mwshc +6 (~3,8 Ko) ; SHC +19 (objet X.509 3 → 14/20
  sous `-size`, SSL 2 3/6, ASK +5). Fonctions bloquantes SHC ramenées à la taille de l'image,
  sauf `ssl_bn_divmod`. 22 patterns nouveaux. Détail en [198](198-units-92.md).
- **Usage** : ~4,2 M jetons estimés (~170 k par fonction), 44 minutes ; lot mwshc ~40 k par
  fonction, lot 1 SHC ~3 M (une compaction).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`5e094df2`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 95** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,7 %, preuves vertes | **87,80 %** ✅ ; 1 355 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 35,5 % des octets | **36,73 %** ✅ (contre 34,78 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [198](198-units-92.md) |

## 2026-12-03 — Phase 96 (speckit `095-unblock-2`) lancée

- Suite des « déblocages ciblés » : options par objet SHC sur les `near` de `dricas_auth` et
  d'`access_ppp_tcp`, `ask_match_attached_chain` ; balayage mwshc des formes des phases 94 et 95.

## 2026-12-03 — Phase 96 : clôture

- **Trois sous-agents** : **+17 fonctions**, une unité complète (`TObjEnePanarms`). mwshc +3
  (~1,5 Ko) ; SHC +14 (`pppapi` sans `-size` +5, `ask_match_attached_chain`, `register` lève
  P9.567, `-size` sur trois fichiers `dricas_*`). 14 patterns nouveaux. Détail en
  [199](199-units-93.md).
- **Usage** : ~1,8 M jetons estimés (~105 k par fonction), 23 minutes. Balayage des options SHC
  épuisé ; balayage des motifs mwshc : 3 `near` levées sur ~60.
- **Intégration** : options de quatre fichiers SHC changées, 40 lignes de `proofs.csv` mises à
  jour ; note de levée sous P9.567.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`33144b11`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 96** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,9 %, preuves vertes | **87,86 %** ❌ ; 1 355 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 37,5 % des octets | **38,08 %** ✅ (contre 36,73 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [199](199-units-93.md) |

## 2026-12-03 — Balayage des `near` relues comme `@addr` (P9.581)

- Agent principal, sans sous-agent : dans un worktree jetable, chaque `// near ADDR nom` des
  115 fichiers qui en gardent devient `// @addr`, puis `tools/run_proofs.sh -v` fichier par
  fichier. **Aucune `near` périmée** (contrôle sur `TNpcPlayer.cpp` : les écarts annoncés de 2 et
  9 octets réapparaissent). Rien à intégrer.

## 2026-12-03 — Phase 97 (speckit `096-shc-1`) lancée

- **Choix de l'utilisateur** après la phase 96 : « SHC seulement ». Trois lots (réserve de 84
  fonctions jamais tentées) : `dricas_auth` ; ASK ; DHCP, PPP et modem.

## 2026-12-03 — Phase 97 : clôture

- **Trois sous-agents SHC** : **+43 fonctions** (`dricas_auth` +14 : X.509 entier, magasin CA ;
  `access_ppp_tcp` +29 : aiguillage ASK 14/14, DHCP, `ppp_pppcon.c` 10/10). 22 patterns
  nouveaux ; notes sous P9.52 et P9.166. Détail en [200](200-units-94.md).
- **Usage** : ~5,6 M jetons estimés (~130 k par fonction), 33 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`a3c557cb`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 97** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,86 %, preuves vertes | **87,86 %** ✅ ; 1 358 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 40 % des octets | **42,42 %** ✅ (contre 38,08 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [200](200-units-94.md) |

## 2026-12-03 — Phase 98 (speckit `097-shc-2`) lancée

- Toujours « SHC seulement ». Trois lots : couche d'enregistrement SSL 3 et fin de miniwave ;
  dictionnaire et segments ASK ; `near` proches de PPP, du modem et de DNS.

## 2026-12-03 — Phase 98 : clôture

- **Trois sous-agents SHC** : **+32 fonctions** (`dricas_auth` +7 : E/S SSL, enregistrements
  SSL 3 ; `access_ppp_tcp` +25 : dictionnaire ASK écrit en entier, 16 `near` du modem et de PPP
  levées). 21 patterns nouveaux ; notes sous P9.100 et P9.146. Détail en [201](201-units-95.md).
- **Usage** : ~2,2 M jetons estimés (~70 k par fonction), 41 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`0cace617`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 98** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,86 %, preuves vertes | **87,86 %** ✅ ; 1 362 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 45 % des octets | **46,75 %** ✅ (contre 42,42 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [201](201-units-95.md) |

## 2026-12-03 — Phase 99 (speckit `098-shc-3`) lancée

- Toujours « SHC seulement », centrée sur les `near` proches (~19 k jetons par fonction en
  phase 98). Trois lots : `dricas_*` ; `ask_*` ; PPP, modem, DNS et libc.

## 2026-12-04 — Phase 99 : clôture

- **Trois sous-agents SHC** (`near` proches) : **+39 fonctions** (`dricas_auth` +13 : MD2 entier,
  DES, SSL 2 ; `access_ppp_tcp` +26 : CHAP entier, `ask_dicfile.c` et `ask_sysdic.c` entiers,
  `ppp_mbuf.c`). 19 patterns nouveaux ; note sous P9.682 ; fonction de calage acceptée (P9.744).
  Détail en [202](202-units-96.md).
- **Usage** : ~5,8 M jetons estimés (~150 k par fonction), 36 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`c46882ec`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 99** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,86 %, preuves vertes | **87,86 %** ✅ ; 1 362 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 49 % des octets | **49,47 %** ✅ (contre 46,75 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [202](202-units-96.md) |

## 2026-12-04 — Phase 100 (speckit `099-shc-4`) lancée

- Toujours « SHC seulement », `near` proches. Trois lots : `dricas_*` non repris ; `ask_*` hors
  dictionnaire ; PPP, modem et libc.

## 2026-12-04 — Phase 100 : clôture

- **Trois sous-agents SHC** (`near` proches) : **+21 fonctions** (ASK +15 : `ask_display.c` et
  `ask_dicfile.c` entiers ; `dricas_auth` +5 ; libc +1). PPP et modem : aucun gain. 17 patterns
  nouveaux ; notes sous P9.346 et P9.501. Détail en [203](203-units-97.md).
- **Usage** : ~6,5 M jetons estimés (~310 k par fonction, double de la phase 99), 37 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`94bc1228`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 100** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,86 %, preuves vertes | **87,86 %** ✅ ; 1 364 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 îlots SHC | ≥ 52 % des octets | **51,03 %** ❌ (contre 49,47 %) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [203](203-units-97.md) |

- **Suite** : rendement en chute ; la direction est soumise à l'utilisateur.

## 2026-12-04 — Phase 101 (speckit `100-ask-1`) lancée

- **Choix de l'utilisateur** après la phase 100 : « ASK seul, 1 lot ». Un sous-agent sur les
  `near` ASK (79) puis la libc jamais tentée.

## 2026-12-04 — Veille sur les autres décompilations Dreamcast

- **Demande de l'utilisateur** : faire le tour des projets de décompilation Dreamcast. Bilan en
  [205](205-veille-decomp-dreamcast.md). Options SHC jamais essayées (`-extra=a=400` et variantes,
  `-aggressive=2`, `-round=nearest`, `-optimize=0`, versions par bibliothèque) et formes de
  source (`if (0) g = 1;`, `(void)&x;`). Aucun projet n'emploie `mwshc` sur Dreamcast.
- Pistes transmises au sous-agent de la phase 101.
- **Suite de la veille** : l'autre décompilation de PSO Ver.2 (PAL) emploie le même CodeWarrior
  (build du 21 mars 2000). Recettes CW01 à CW22 notées en [205](205-veille-decomp-dreamcast.md).
  Sa zone SHC non reproduite (un `nop` après chaque `mov Rm,r0`) vient de `-extra=a=400` :
  vérifié avec nos SHC. Nos îlots n'ont pas cette marque.

## 2026-12-04 — Phase 101 : clôture

- **Un sous-agent SHC (ASK)** : **+8 fonctions** (`ask_sysdic.c` +3, `ask_dispatch`,
  `ask_udic.c` +4 par alignement de pool, P9.862). Pistes de la veille sans effet sur ASK.
  Détail en [204](204-units-98.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`5cdb7e7a`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 101** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | ≥ 87,86 %, preuves vertes | **87,86 %** ✅ ; 1 364 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 | ≥ 10 fonctions SHC | **8** ❌ ; îlots 51,31 % |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ [204](204-units-98.md) |

- **Suite** : à choisir avec l'utilisateur (écritures mortes ; recettes CodeWarrior sur le jeu).

## 2026-12-04 — Phase 102 (speckit `101-cw-1`) lancée

- **Décisions de l'utilisateur** après la phase 101 : écritures mortes admises si un commentaire
  les signale ; suite « Jeu : recettes CodeWarrior » (docs/205). Trois lots mwshc sur les
  142 `near` du jeu, fichiers disjoints.

## 2026-12-04 — Phase 102 : clôture

- **Trois sous-agents mwshc** (recettes CodeWarrior, docs/205) : **+35 fonctions du jeu**
  (31 `near` levées sur 142, plus 4 hors brief ; `TObjPlayer_8C01E5C0` +17). Recettes de l'autre
  décompilation PSO : CW18 5 fois, CW22 2, CW17 1, CW03 1 ; formes nouvelles plus rentables
  (De Morgan, `p == 0`, clé signée, `(void)v;`). 23 patterns nouveaux ; notes sous P8.425 et
  P8.557. Détail en [206](206-units-99.md).
- **Usage** : ~2,6 M jetons estimés (~75 k par fonction), 28 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`4b264538`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 102** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 87,86 %, preuves vertes | **88,11 %** ✅ ; 1 364 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 `near` levées | ≥ 15 | **31** ✅ (+4 hors brief) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé, par recette | ✅ [206](206-units-99.md) |

## 2026-12-04 — Phase 103 (speckit `102-cw-2`) lancée

- Suite de la phase 102 : formes nouvelles (De Morgan, `p == 0`, `(void)v;`…) et CW18 sur les
  111 `near` du jeu restantes, grosses comprises. Trois lots mwshc, fichiers disjoints.

## 2026-12-04 — Phase 103 : clôture, puis pause

- **Trois sous-agents mwshc** : **+19 fonctions du jeu** ; impasse fneg/float de `TObjAction`
  (P8.1121) levée. 20 patterns nouveaux ; notes sous P8.1121 et P8.722. Détail en
  [207](207-units-100.md).
- **Usage** : ~2,7 M jetons estimés (~140 k par fonction), 27 minutes.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`6fec4b9b`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 103** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 88,11 %, preuves vertes | **88,33 %** ✅ ; 1 364 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 `near` levées | ≥ 15 | **19** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-004 usage | relevé, par forme | ✅ [207](207-units-100.md) |

- **Pause** demandée par l'utilisateur (redémarrage de la machine). Les scripts d'intégration du
  dossier temporaire sont versionnés : `tools/phase_passes.sh`, `tools/phase_rows.py`.

## 2026-12-04 — Phase 104 (speckit `103-cw-3`) lancée

- Reprise après le redémarrage de la machine. Trois lots mwshc sur les 92 `near` du jeu
  restantes, fichiers disjoints.

## 2026-12-04 — Phase 104 : clôture

- **Trois sous-agents mwshc** : **+56 fonctions du jeu** (~44,9 Ko) ; 43 patterns nouveaux ; notes
  sous P8.945 et P8.1385. Détail en [208](208-units-101.md).
- **Écart à la consigne** : deux lots ont compilé des milliers de variantes ; preuves gardées.
- **Point fixe** (Ghidra 12.1.2) : passe 3 identique à la passe 2 (`b0838f45`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 104** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 88,33 %, preuves vertes | **90,26 %** ✅ ; 1 364 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 `near` levées | ≥ 12 | **56** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 3 passes ; 0 échec |
  | SC-004 usage | relevé | ⚠️ appels et durées seulement ; jetons non mesurés par deux lots |

## 2026-12-04 — Phase 105 (speckit `104-cw-4`) lancée

- Recensement : 384 fonctions du jeu (155 Ko) sans preuve ni `near`, presque toutes d'anciennes
  impasses. Trois lots mwshc les reprennent, structure de l'image d'abord.

## 2026-12-04 — Phase 105 : clôture

- **Trois sous-agents mwshc** : **+237 fonctions du jeu** (102 Ko) ; 60 patterns nouveaux. Détail en
  [209](209-units-102.md).
- **Première série de passes en échec** (`check_types`) : trois étiquettes `@addr` placées avant une
  aide inline ; corrigées, passes relancées.
- **8C264804** repassée en `near` (relecture `volatile` artificielle, non retenue).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`18c28d29`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 105** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 90,26 %, preuves vertes | **95,96 %** ✅ ; 1 376 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 40 | **237** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes, après une série en échec corrigée |
  | SC-004 usage | relevé | ⚠️ appels et durées seulement |

## 2026-12-04 — Phase 106 (speckit `105-cw-5`) lancée

- Trois lots mwshc sur les 163 `near` du jeu et 6 fonctions jamais écrites.

## 2026-12-04 — Phase 106 : clôture

- **Trois sous-agents mwshc** (interrompus par la limite d'usage, repris) : **+70 fonctions du jeu**
  (21,8 Ko) ; 41 patterns nouveaux. Détail en [210](210-units-103.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`0b3b03c1`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 106** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 95,96 %, preuves vertes | **97,17 %** ✅ ; 1 377 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 50 | **70** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ⚠️ appels et durées depuis la reprise seulement |

## 2026-12-04 — Phase 107 (speckit `106-cw-6`) lancée

- Deux lots mwshc sur les 99 `near` du jeu restantes.

## 2026-12-04 — Phase 107 : clôture

- **Deux sous-agents mwshc** : **+24 fonctions du jeu** (9,3 Ko) ; 17 patterns nouveaux. Structure locale
  à un champ admise par l'utilisateur, avec commentaire. Détail en [211](211-units-104.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`6908ff23`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 107** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 97,17 %, preuves vertes | **97,69 %** ✅ ; 1 377 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 `near` levées | ≥ 20 | **24** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé, décide de la suite | ✅ ~15 appels par fonction (5 à 8 avant) |

- **Pause** demandée par l'utilisateur après la phase 107.

## 2026-12-05 — Phase 108 (speckit `107-shc-5`) lancée

- Reprise après la pause. Un lot d'essai SHC : écrire à neuf, comme pour le jeu en phase 105.

## 2026-12-05 — Phase 108 : clôture

- **Un sous-agent SHC** : **+72 fonctions** (15,2 Ko) ; 22 patterns nouveaux. Détail en
  [212](212-units-105.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`37853d54`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 108** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 îlots SHC | > 51,31 %, preuves vertes | **62,50 %** ✅ ; 1 381 fichiers, 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 15 | **72** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé, dit s'il faut continuer | ✅ ~6,6 appels par fonction : continuer |

## 2026-12-05 — Phase 109 (speckit `108-shc-6`) lancée

- Trois lots SHC sur les 209 `near` restantes : ASK ; DRICAS ; PPP, modem, réseau et libc.

## 2026-12-05 — Phase 109 : clôture

- **Trois sous-agents SHC** : **+87 fonctions** (13,5 Ko) ; 41 patterns nouveaux. Détail en
  [213](213-units-106.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`2359aa10`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 109** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 îlots SHC | > 62,50 %, preuves vertes | **72,48 %** ✅ ; 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 50 | **87** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ ~9 appels par fonction |

## 2026-12-05 — Phase 110 (speckit `109-shc-7`) lancée

- Deux lots SHC sur les 122 `near` restantes.

## 2026-12-05 — Phase 110 : clôture

- **Deux sous-agents SHC** : **+15 fonctions** (2,8 Ko) ; 21 patterns nouveaux. Détail en
  [214](214-units-107.md).
- **Décisions de l'utilisateur** : aide en ligne qui rend une constante admise avec commentaire ; suite
  sur les 75 `near` du jeu ; plus d'économie de jetons, surtout en fin de projet.
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`eb79bf2d`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 110** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 îlots SHC | > 72,48 %, preuves vertes | **74,54 %** ✅ ; 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 30 | **15** ❌ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ ~20 appels par fonction |

## 2026-12-05 — Phase 111 (speckit `110-cw-7`) lancée

- Quatre lots mwshc sur les 75 `near` du jeu (40 Ko), plafonds relevés.

## 2026-12-05 — Phase 111 : clôture

- **Quatre sous-agents mwshc, chacun relancé une fois** : **+15 fonctions du jeu** (9,8 Ko) sur
  75 `near` ; 15 patterns nouveaux. Détail en [215](215-units-108.md).
- **Point fixe** (Ghidra 12.1.2) : passe 2 identique à la passe 1 (`efa29858`) ; 0 contradiction ;
  0 échec ; `check_types` sans erreur.
- **Bilan de la phase 111** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 jeu | > 97,73 %, preuves vertes | **98,27 %** ✅ ; 0 échec, 0 contradiction ✅ |
  | SC-002 fonctions | ≥ 15 | **15** ✅ |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ ~100 appels, ~80 k jetons par fonction |

## 2026-12-05 — Phase 112 (speckit `111-bounds-1`) lancée

- Débuts de fonction manquants : `proof_starts()` lit aussi `tests/mwshc/shc/*.c` (7 débuts prouvés
  sans ligne) ; deux lots sur 16 trous de code sans fonction (~9 Ko, entrées de prologue détectées).

## 2026-12-05 — Phase 112 : clôture

- **Débuts de fonction manquants** : `proof_starts()` lit les `.c` SHC ; 22 fonctions SHC entrent dans
  la base, 15 nouvelles preuves ; deux lots classent 15 trous de code. Détail en
  [216](216-bounds-1.md).
- **Passes** : première série à 7 contradictions `nom-generique` (débuts créés sans nom) ; noms ajoutés
  à `sdk-analysis-names.csv`, puis point fixe à la passe 2 (`71bddec5`) : 0 contradiction, 0 échec,
  `check_types` sans erreur.
- **Bilan de la phase 112** :

  | Critère | Visé | Obtenu |
  |---|---|---|
  | SC-001 7 preuves SHC comptées | oui | ✅ (et 15 de plus) ; 0 contradiction |
  | SC-002 trous classés | 15 | ✅ 15 (9 fonctions nouvelles, 8 fins de fonction connue) |
  | SC-003 point fixe | ≤ 3 passes, 0 échec | ✅ 2 passes ; 0 échec |
  | SC-004 usage | relevé | ✅ 265 appels, 34 min |

## 2026-12-05 — Phase 113 (speckit `112-jumptables-1`) lancée

- Tables de saut : 572 fonctions prouvées ont un corps Ghidra tronqué (~149 Ko). Un sous-agent outille
  la reconstruction (script Ghidra), contrôle par la taille des preuves.

## 2026-12-05 — Phase 113 close

- `tools/jump_tables.py` (499 tables, `symbols/jump-tables.csv`) et `ApplyJumpTables.java` : corps
  tronqués de fonctions prouvées 62 → 3, +17 940 octets dans `functions.csv`. Faux début SHC supprimé
  (P1.23). Mesure : 98,29 % du jeu, SHC 1 041/1 174 (73,91 %). Point fixe à la passe 1 (`0b5d63e1`),
  0 échec, 0 contradiction. Bilan : [217](217-jumptables-1.md).

## 2026-12-05 — Phase 114 (speckit `113-jumptables-2`) lancée

- Suite des tables de saut : faux début 8C04A718, 25 tables SHC de `sdk_text`, `TLobbyBall_render`,
  outil de contrôle des corps. Un sous-agent outilleur.

## 2026-12-05 — Phase 114 close

- Faux début 8C04A718 supprimé (règle `tail`), 25 tables SDK, `tools/check_bodies.py` dans
  `rebuild.sh`. 20 030 fonctions ; jeu 98,30 %. Point fixe à la passe 1 (`a006fade`), 0 échec,
  0 contradiction. Cause de `TLobbyBall_render` : données de RAM marquées `CONSTANT` (phase 115).
  Bilan : [218](218-jumptables-2.md).

## 2026-12-05 — Phase 115 (speckit `114-mutability-1`) lancée

- Données de RAM marquées `CONSTANT` par `DreamcastRE.java` : post-script de mutabilité, tri de
  `game_data`. Un sous-agent outilleur.

## 2026-12-05 — Phase 115 close

- `ApplyMutability.java` et `symbols/data-writes.csv` : variables de RAM rendues mutables ;
  `TLobbyBall_render` retrouve son `switch` ; 49 fonctions mieux lues. Point fixe à la passe 1
  (`14fc1bf3`), 0 échec, 0 contradiction. Bilan : [219](219-mutability-1.md).

## 2026-12-05 — Phase 116 (speckit `115-decomp-warnings-1`) lancée

- Avertissements du décompilateur ; les 99 615 « unreachable block » sont du bruit `fmov`/FPSCR.SZ.
  Un sous-agent outilleur.

## 2026-12-05 — Phase 116 close

- Bruit FPSCR retiré de `build/decomp` (97 093 lignes) ; sauts de queue en `CALL_RETURN`, retours des
  appelants préservés (régression trouvée à la relecture, corrigée) ; 102 données SDK `WRITABLE`.
  102 fonctions mieux lues. Point fixe à la passe 1 (`1871a9e6`), 0 échec, 0 contradiction. Bilan :
  [220](220-decomp-warnings-1.md).

## 2026-12-05 — Phase 117 (speckit `116-decomp-warnings-2`) lancée

- Restes des avertissements : boucles infinies (`volatile`), bruit `shld`/`shad`/`div1`, tables
  `_quick_*mvn`, Heritage et restarts. Un sous-agent outilleur.

## 2026-12-06 — Phase 117 close

- Attentes actives en `volatile` (`symbols/volatile.csv`, MMIO), bruit `shld`/`shad`/`div1` retiré,
  `_quick_mvn` en `switch`, délai de code mort `ram` à 3. 63 fonctions changées, 0 recul de type.
  Point fixe à la passe 1 (`315fc450`), 0 échec, 0 contradiction. Bilan : [221](221-decomp-warnings-2.md).

## 2026-12-06 — Phase 118 (speckit `117-decomp-warnings-3`) lancée

- Délai de pile par fonction (liste relue), 8C3DE7A6, read-only de `sdk_text`. Un sous-agent outilleur.

## 2026-12-06 — Phase 118 close

- Délai de pile par fonction (37 lignes relues), `atcom_cmd_answer` 8C3DE7A6, read-only 5 → 2.
  Heritage 32 → 2, Exceeded 22 → 3. Point fixe à la passe 1 (`78e7586a`), 0 échec, 0 contradiction,
  0 recul de type. Bilan : [222](222-decomp-warnings-3.md).

## 2026-12-06 — Phase 119 (speckit `118-shc-8`) lancée

- `permute.py` pour SHC, puis quatre lots sur les 125 `near` SHC.

## 2026-12-06 — Phase 119 close

- `permute.py` pour SHC ; quatre lots sur les `near` SHC. +26 fonctions (1 067/1 175, 78,10 %),
  début nouveau 8C22FFC4, 27 patterns P9. 86 `near` SHC restent. Bilan : [223](223-shc-8.md).

## 2026-12-06 — Phase 120 (speckit `119-shc-9`) lancée

- Second passage sur les 86 `near` SHC, quatre lots, depuis les impasses de la phase 119.

## 2026-12-06 — Phase 120 close

- Second passage sur les `near` SHC, quatre lots. +13 fonctions (1 080/1 175, 79,98 %), 21 patterns P9,
  73 `near` SHC restent. Point fixe à la passe 1 (`2e3b291c`), 0 contradiction, 0 recul de type.
  Bilan : [224](224-shc-9.md).

## 2026-12-06 — Phase 121 (speckit `120-cw-8`) lancée

- Second passage sur les 56 `near` du jeu, quatre lots de 14.

## 2026-12-06 — Phase 121 close

- Second passage sur les `near` du jeu, quatre lots. +7 fonctions (13 871, 98,52 %), 4 unités complètes,
  7 patterns P8, 49 `near` du jeu restent. Point fixe à la passe 1 (`f6ea4f7e`), 0 contradiction.
  Bilan : [225](225-cw-8.md).

## 2026-12-06 — Phase 122 (speckit `121-near-3`) lancée

- `near` du jeu et SHC depuis la forme saine, quatre lots (deux SHC, deux jeu).

## 2026-12-06 — Phase 122 close (docs/226)

- Sept lots. Jeu +3 (13 874, 98,60 %, 1 166 unités) ; SHC 1 080 → 1 115/1 176 (84,53 %).
- Nouveau : `// @library katana:` prouve une fonction identique à un membre ELF du Katana SDK R10.1
  (lots 5 et 7, 31 fonctions). Début nouveau 8C12C408 ; `njFadeDisable`/`njFadeEnable` nommées.
- Forme saine : 4 gains sur 7 recompilés ; lots 2 et 3 sans gain.
- Point fixe à la passe 2 (`ffa67f81`), 0 contradiction, 0 échec.

## 2026-12-06 — Phase 123 (speckit `122-near-4`) lancée

- Sept lots : trois SHC, deux du jeu (`near`, troisième passage) ; `sdk_text` par la bibliothèque ;
  bornes et débuts.

## 2026-12-06 — Phase 123 close (docs/227)

- Sept lots. Jeu +4 et 8C23CA08 rattachée (13 879, 98,68 %, 1 168 unités) ; SHC +1 (1 115/1 174, 84,85 %).
- Nouveau : `sdk_matched` 3 380/4 894 (78,37 %), preuves de `sdk_text` générées par la bibliothèque.
  93 membres englobants rejetés après un échec de `check_bodies`.
- P8.2580 (locales de bloc remontées) : 3 gains. P8.2600 : `-O3` pour `TObjCMAssignMenu`.
- Point fixe à la passe 2 (`37903874`), 0 contradiction, 0 échec, 20 045 fonctions.

## 2026-12-06 — Phase 124 (speckit `123-near-5`) préparée

- Spec écrite ; lots non lancés (fin du créneau de 20h).
- Lancée à 21:40 : six lots (permute, jeu ×2, SHC ×2, `sdk_text` englobant).

## 2026-12-06 — Phase 124 close (docs/228)

- Six lots. Jeu inchangé (13 879, 98,68 %) ; SHC +3 (1 118/1 174, 85,59 %).
- `sdk_matched` 3 380 → 3 799/4 894 (88,18 %) : membres englobants prouvés par tranches.
- `permute.py` : mutations de portée ; aucun gain nouveau en mwshc, sans effet en SHC (P9.1280).
- Point fixe à la passe 1 (`32b2f962`), 0 contradiction, 0 échec.

## 2026-12-06 — Phase 125 (speckit `124-near-6`) lancée

- Quatre lots : `near` à petit écart en profondeur (jeu ×2, SHC), outils.

## 2026-12-07 — Phase 125 close (docs/229)

- Quatre lots. Jeu +1 (8C0CC604 ; 13 880, 98,73 %, 1 169 unités) ; SHC +1 (`mdmOpen` ; 1 119/1 174, 85,79 %).
- `permute.py` : garde-fous de sens, mesure unique avec `mw_compare.py`. 8C12BA18 renommée `log10`.
- P8.2680 : impasse commune de quatre `near` du jeu.
- Point fixe à la passe 2 (`9955556b`), 0 contradiction, 0 échec.

## 2026-12-07 — Phase 126 (speckit `125-near-7`) lancée

- Six lots : `near` à écart moyen (jeu ×2, SHC ×2), `sdk_text` par une autre version du kit, outils.

## 2026-12-07 — Phase 126 close (docs/230)

- Six lots. Jeu +2 (13 882, 98,77 %, 1 171 unités) ; SHC +3 (1 122/1 174, 86,19 %).
- `sdk_matched` 3 799 → 4 141/4 894 (93,46 %) par le Katana SDK R11b (archive.org, trois membres du zip).
- `permute.py` : garde-fous de dépendance ; `mw_compare.py --diff` aligné par adresse.
- Trois preuves anciennes sous `#pragma opt_common_subs off` trouvées (P8.326) : phase 127.
- Point fixe à la passe 1 (`fc185f31`), 0 contradiction, 0 échec.

## 2026-12-07 — Phase 127 (speckit `126-near-8`) lancée

- Six lots : preuves sans pragma, `near` par les types (jeu, SHC ×2), renommages R11b, outils.

## 2026-12-07 — Phase 127 close (docs/231)

- Six lots. Jeu et SHC inchangés (13 882, 98,77 % ; 1 122/1 174, 86,19 %) ; huit `near` SHC en baisse.
- Plus aucun `#pragma opt_*` dans les preuves ; trois `volatile` artificiels remplacés par `&x;` (P8.2762).
- `sdk_matched` 4 141 → 4 608/4 894 (93,87 %) : sept renommages R11b, 460 fonctions courtes par ancrage.
- `permute.py --types`. Point fixe à la passe 2 (`eef773e9`), 0 contradiction, 0 échec.

## 2026-12-07 — Phase 128 (speckit `127-near-9`) lancée

- Six lots : `near` du jeu à grand écart (×2), SHC (×2), `sdk_text` restant, build de mwshc et hygiène.

## 2026-12-07 — Phase 128 close (docs/232)

- Six lots. Jeu inchangé (13 882, 98,77 %) ; SHC +2 (`des_set_key`, `asn1_get_utctime` ; 1 124/1 174, 86,48 %).
- `sdk_matched` 4 608 → 4 712/4 894 (96,41 %) : code statique de tête, ordre du lien, préfixe.
- Aucun autre build de mwshc public ; 15 zones `auto_inline off` retirées ; 17 `// doublon`.
- NETSDK104 téléchargé avec l'accord de l'utilisateur : sans gain en `sdk_text`, gardé hors dépôt.
- Point fixe à la passe 1 (`9d1b57ae`), 0 contradiction, 0 échec. Pause demandée par l'utilisateur.

## 2026-12-09 — Phase 129 (speckit `128-near-10`) lancée

- Six lots : `near` du jeu par d'autres formes (×2), SHC SSLeay et ASK/PPP, NETSDK104, bornes de `sdk_text`.

## 2026-12-09 — Phase 129 close (docs/233)

- Six lots. Jeu inchangé (13 882, 98,77 %) ; six grands écarts en baisse (8C168D64 332 → 44, 8C1C47C4 114 → 18…).
- SHC +24 : 1 148/1 177 (92,66 %). NETSDK104 lu par `tools/sysrof.py` : ASK, IRC, PPP identiques à l'octet (+22) ; x509 (+2).
- `sdk_matched` 4 752/4 912 (96,77 %) : 23 débuts ajoutés, deux faux débuts retirés (+31), module `os` de TCP (+9).
- Point fixe à la passe 1 (`07579120`), 0 contradiction, 0 échec. Commits locaux : l'utilisateur pousse.

## 2026-12-09 — Phase 130 (speckit `129-near-11`) lancée

- Cinq lots : `near` du jeu (×2), `near` SHC, artifices des preuves, noms de NETSDK104.

## 2026-12-09 — Phase 130 close (docs/234)

- Cinq lots. Jeu, SHC et `sdk_text` inchangés (13 882, 98,77 % ; 1 148/1 177 ; 4 752/4 912).
- 242 fonctions SHC et 86 globales nommées d'après NETSDK104 ; 27 sources suivent (1 596 remplacements).
- 26 artifices retirés (`&x;`, lectures mortes) ; 60 gardés avec leur écart. `ssl2_write_record` 30 → 22.
- Point fixe à la passe 2 (`986401256`), 0 contradiction, 0 échec. Commit local.

## 2026-12-09 — Phase 131 (speckit `130-near-12`) lancée

- Cinq lots : `near` du jeu (×2), lectures `(void)` des constructeurs, SHC, données de NETSDK104.

## 2026-12-09 — Phase 131 close (docs/235)

- Cinq lots. Jeu +1 (8C120550 ; 13 883, 98,78 %, 1 172 unités) ; SHC et `sdk_text` inchangés.
- P8.2960 : un pragma agit sur la fonction précédente. P8.3003 (affectation chaînée) dans 19 preuves ; 5 artifices retirés.
- 64 globales (NETSDK104 et R10.1 de `roc_k56`) ; bornes 8C3C1400 et 8C3C14E0 `certain` ; 160 restes de `sdk_text` classés.
- Point fixe à la passe 1 (`fffbd5d5`), 0 contradiction, 0 échec. Commit local.

## 2026-12-09 — Phase 132 (speckit `131-near-13`) lancée

- Quatre lots : P8.2960 sur les `near` du jeu, constructeurs sans artifice, `sdk_equiv`, SHC et données.

## 2026-12-09 — Phase 132 close (docs/236)

- Quatre lots. Jeu +1 (8C124EC4 ; 13 884, 98,81 %, 1 173 unités) ; SHC et `sdk_matched` inchangés.
- P8.2960 borné : 4 `near` différées sur 40 (P8.3020). Copie chaînée de `max_hp` (P8.3040) ; 4 lectures mortes retirées.
- `sdk_equiv` 66/4 912 (`tools/sdk_equiv.py`, contrôle dans `rebuild.sh`) ; `AskDicHeader` ; `sygRtcDbgLog*` corrigés ; 9 noms de bibliothèque.
- Point fixe à la passe 1 (`a4a2cf9c`), 0 contradiction, 0 échec. Commit local. Pause demandée par l'utilisateur.

## 2026-12-11 — Phase 133 (speckit `132-near-14`) lancée

- Quatre lots : `near` du jeu, blocs des constructeurs, noms de `sdk_text`, lectures mortes et SHC.

## 2026-12-11 — Phase 133 (speckit `132-near-14`) close

| Critère | Visé | Obtenu |
|---|---|---|
| Fonctions du jeu prouvées | en hausse, sinon impasses documentées | inchangé (13 884, 98,81 %) ; impasses dans docs/237 |
| Artifices | en baisse | lectures mortes 48 → 13 (12 forme ordinaire, 21 aide P8.3080, 3 écritures mortes P8.3100) |
| `sdk_equiv` | remesuré | 66 → 75/4 912 (0,85 %) |
| SHC | en hausse | inchangé (1 148/1 177) |
| Contrôles | 0 échec, 0 contradiction, point fixe | 1 410/1 410 ; 0 ; point fixe dès la passe 1 |

- Bilan : docs/237-near-14.md. `permute.py --max-minutes` vérifié à chaque résultat.

## 2026-12-11 — Phase 134 (speckit `133-artifices-1`) lancée

- Quatre lots : artifices restants du jeu, `near` avec les formes nouvelles, SHC, `sdk_text`.

## 2026-12-11 — Phase 134 (speckit `133-artifices-1`) close

| Critère | Visé | Obtenu |
|---|---|---|
| Fonctions du jeu prouvées | en hausse, sinon impasses documentées | +1 (13 885, 98,82 %, 1 174 unités) |
| Artifices | en baisse | jeu (lot 1) 22 → 13 ; lectures mortes 13 → 8 ; SHC 7 → 6 |
| `sdk_equiv` | remesuré | 75 → 79/4 912 (0,89 %) |
| SHC | en hausse | inchangé (1 148/1 177) |
| Contrôles | 0 échec, 0 contradiction, point fixe | 1 410/1 410 ; 0 ; point fixe dès la passe 1 |

- Bilan : docs/238-artifices-1.md.

## 2026-12-11 — Phase 135 (speckit `134-sdksrc-1`) lancée

- Quatre lots : sources C des `dl_*` et outillage `sdk_src`, autres restes de `sdk_text`, SHC, bornes et restes du jeu.

## 2026-12-11 — Phase 135 (speckit `134-sdksrc-1`) close

| Critère | Visé | Obtenu |
|---|---|---|
| Fonctions prouvées | en hausse | jeu +1 (13 886) ; SHC +9 (1 157/1 188) ; `sdk_matched` +4 (4 756/4 917) ; `sdk_src` 72 (nouveau) |
| Bornes | corrigées | `trim` (`njTexMemCopy`, `_slow_strcmp1`), 17 lignes, plus aucun recouvrement |
| Contrôles | 0 échec, 0 contradiction, point fixe | 1 425/1 425 ; 0 ; point fixe (passes relancées après régénération des `.equiv`) |

- Bilan : docs/239-sdksrc-1.md. `sdk_equiv` 79 → 51 : 28 fonctions prouvées en C passent à `sdk_src`.

## 2026-12-11 — Phase 136 (speckit `135-sdksrc-2`) lancée

- Quatre lots : Sofdec, Shinobi, réseau en source C ; symboles et bornes.

## 2026-12-11 — Phase 136 (speckit `135-sdksrc-2`) close

| Critère | Visé | Obtenu |
|---|---|---|
| `sdk_src` | en hausse | 72 → 125/4 924 (1,45 % des octets) |
| `sdk_equiv` | régénéré | 51 → 16 (fonctions prouvées en C sorties) |
| Symboles | débuts et noms versés | 7 débuts (20 087 fonctions) ; globales +29, −1, 6 renommées |
| Jeu, SHC | inchangés | 13 886 (98,84 %) ; 1 157/1 188 |
| Contrôles | 0 échec, 0 contradiction, point fixe | 1 427/1 427 ; 0 ; point fixe dès la passe 1 ; aucun type de retour changé |

- Bilan : docs/240-sdksrc-2.md.

## 2026-12-11 — Phase 137 (speckit `136-sdksrc-3`) lancée

- Quatre lots : Sofdec, gdfs, réseau, reste de Shinobi et symboles. Les 43 `near` restantes de `sdk_text`.

## 2026-12-11 — Phase 137 close

- 12 des 43 `near` de `sdk_text` passent en source C (Sofdec 6, gdfs 2, réseau 4, Shinobi 0) ; 31 restent avec un écart mesuré.
- `sdk_src` 125 → 137 (1,67 %), `sdk_equiv` 16 → 12, 14 contre-épreuves ; `sdk_matched` 4 756/4 924 inchangé.
- Symboles : 11 globales de gdfs, `mwl_chk_dfno_state` tranchée en trois mots, 8C3870E4 `syExtChkConnect`, quatre retours `f32`.
- 1 427 preuves, 0 échec ; point fixe à la passe 2 ; 0 contradiction ; types de retour : 4 changés vers `f32`, aucun recul.
- Bilan : docs/241-sdksrc-3.md.

## 2026-12-11 — Phase 138 (speckit `137-arch-1`) lancée

- Demande de l'utilisateur : documenter l'architecture pour qu'un agent futur propose des patchs SH-4.
- Quatre lots de documentation : moteur, réseau, jeu, guide de patch SH-4. Sortie : `docs/arch/`.
- `tools/arch_check.py` contrôle les adresses, noms et chemins cités. Rien ne change dans `symbols/`, `tests/`, `build/`.

## 2026-12-11 — Phase 138 close

- `docs/arch/` : 20 documents, 9 432 lignes. Moteur (10 à 13), réseau (20 à 23), jeu (30 à 37), guide de patch SH-4 (40, 41), index (00), entrée (README).
- 5 755 adresses citées (3 215 avec leur nom), 1 123 chemins ; `tools/arch_check.py` : 0 erreur. Auto-contrôles des lots (20 tirages) : 18 à 20 sur 20, écarts corrigés.
- Relu par l'agent principal dans l'image : zone libre 8C296BA0..8C299674 (10 964 octets à zéro, aucune référence), table des modes (12 octets), table des commandes (traitant en +8), table des sous-commandes (+4), 369 opcodes de quête remplis.
- `arch_check.py` étendu par le lot 4 : zone du tas, mode `--where`, liens relatifs.
- `symbols/`, `tests/`, `build/` inchangés : pas de passe de reconstruction.
- Corrections de `symbols/` relevées (vtables mal nommées, anciens noms de `proofs.csv`, tables sans nom) : fin de `docs/arch/README.md`.

## 2026-12-11 — Phase 139 (speckit `138-cloture`) lancée

- Clôture : corrections de `symbols/` relevées par docs/arch, relecture contradictoire de docs/arch, reproductibilité depuis un clone neuf, bilan du projet. Dernière phase de l'enchaînement.

## 2026-12-11 — Phase 139 close ; fin de l'enchaînement

- Lot 1 : 10 noms de vtable corrigés (`symbols/vtable-class-fixes.csv`), colonne `item` de `proofs.csv` alignée, champs de `TQuestThread`, 12 globales (tables nommées), `text_escape_value_table` en 8C290020.
- Lot 2 : relecture contradictoire de docs/arch : 60 tirages, 53 justes, 6 imprécis, 1 faux ; tout corrigé.
- Lot 3 : clone neuf, reconstruction identique (seul `coverage-history.csv` diffère, réécrit par `coverage.py`).
- Lot 4 : `docs/243-bilan-projet.md` ; point de reprise de CLAUDE.md condensé.
- Point fixe à la passe 1, 0 contradiction, 0 type de retour changé ; comptes inchangés (jeu 13 886, `sdk_src` 137, `sdk_equiv` 12).
- Bilan : docs/242-cloture.md. Les phases ne s'enchaînent plus : la suite se fait à la demande de l'utilisateur.

## 2026-12-12 — Phase 140 (speckit `139-image-1`) : image jouable

- Demande de l'utilisateur : refaire une image jouable. Agent principal seul.
- `tools/cdi_patch.py` : EDC/ECC recalculés identiques sur les 2 067 secteurs de `DP_ADDRESS.JPN` ; aller-retour à vide identique (sha1 du CDI).
- `tools/make_patch.py` : fonction recompilée depuis sa preuve, symboles lus dans l'image, liaison en zone libre et détour d'entrée.
- Essai : 8C012884 `enemy_award_experience` ×10, lié en 8C296D00 ; CDI dans `pso/scratch/p140/` (hors dépôt). Essai Flycast et console : à faire par l'utilisateur.
- Bilan : docs/244-image-1.md.

## 2026-12-12 — Phase 141 (speckit `140-relink-1`) : relink A complet

| Critère | Visé | Obtenu |
|---|---|---|
| `tools/relink.sh` | sha1 de `dp_address.dec` | `cf11fa9e…` identique, aussi depuis un clone neuf (8,5 s, cache vide) |
| Objets | mwshc, SHC, `sdk_matched`, `sdk_src` | les six catégories ; 3 265 113 octets (77,17 %), 21 087 morceaux |
| Blobs | tirés de l'image à la construction | 966 151 octets, `.incbin` de `dp_address.dec` ; aucun binaire versionné |
| Conflits de noms, addend `R_SH_DIR32` | réglés dans l'outil | 35 noms globaux en conflit renommés par morceau ; addend écrit dans le mot |

- Sous-agent Opus en worktree. Base : le prototype de l'étude `pso-v2-ep2/docs/04`.
- Sections entières des objets ELF déduites des relocations (chaînes mwshc, `DSG`/`CSG` Katana) : +78 211 octets.
- `mwldshx` essayé : addends appliqués ; non retenu pour A (un segment par morceau), candidat pour l'extension.
- Reste en blob : données du jeu (871 303 octets), `near` et assembleur (41 694), données de `sdk_text`.
- Bilan : docs/246-relink-1.md.

## 2026-12-12 — Phase 142 (speckit `141-extension-1`) : chargeur, disque et extension de code

| Critère | Visé | Obtenu |
|---|---|---|
| Chargeur lu (L2) | décodage, longueur, somme, saut | `1ST_READ.BIN` lit le fichier entier en 8C800000 ; `IWASHI.SEA` (code) décode 0x0010241C mots fixes vers 8C010000 ; aucune somme ; `KATSUO.SEA` saute par le mot 8C01002C |
| Marge du disque | 169 secteurs à vérifier | 167 secteurs utiles (342 016 octets) ; les 2 derniers sont la fin de piste (forme 2) |
| Outil disque (L2) | fichier allongé, relu | `tools/cdi_iso.py` : ISO9660 dans le CDI, `--replace` avec déplacement de `1ST_READ.BIN`, aller-retour à vide identique |
| Extension (L3) | réserve, lien, talon | réserve 8CF80000..8D000000 par `system_init` recompilée ; `tools/extension.py` (mwshc → `.s` → `sh-elf-ld`) ; talon de 220 octets en 8C296D00 |
| Démonstration | texte visible, expérience ×10 | `ext/demo142/` ; CDI `pso/scratch/p142/PSOV2_EP_ext_demo.cdi` (sha1 `698825e8…`), hors dépôt |
| Contrôles sans émulateur | relecture, désassemblage, tas | faits ; talon essayé sous `qemu-sh4` (processeur seul) ; relink A toujours `cf11fa9e…` |

- Sous-agent Opus en worktree. Essai Flycast et console : l'utilisateur (T006, procédure dans docs/247 §5).
- `IWASHI.SEA` et `KATSUO.SEA` sont du code sur le disque de l'EP ; `KATSUO.SEA` efface 8C004000..8C008000 (la garde `low_ram_guard`).
- Bilan : docs/247-extension-1.md.

## 2026-12-12 — Phase 143 (speckit `142-ui-1`) : interface GC portée par l'extension (I1, I2)

| Critère | Visé | Obtenu |
|---|---|---|
| Comportement GC établi | lecture du code GC, noms et champs DC | 6 classes lues ; `TWindowPartyStatus` = coéquipier du DC relayouté ; `TWindowMenuTeamStatus` = liste des parties déjà sur DC ; les 3 classes I2 servent du contenu absent du DC |
| Sources mwshc, branchées | `ext/ui143/` | 4 sources, 3 424 octets + 32 de `.bss`, 8 mots de branchement (vtables, littéraux) |
| Activables séparément | manifestes ou options | `party.json`, `demo.json`, `cost.json`, `ext.json` (les trois, par `include`) |
| Aucun code GC recopié | réécriture | oui ; structures et appels DC |
| Contrôles sans émulateur | relink, lien, désassemblage, taille, 8C004000 | relink A `cf11fa9e…` ; 49 symboles résolus ; branchements relus ; talon OK sous `qemu-sh4` ; `ext/demo142` inchangé |
| CDI hors dépôt | procédure d'essai | `pso/scratch/p143/PSOV2_EP_ui143.cdi` (sha1 `d5cb8461…`), démo 142 retirée ; docs/248 §5 |

- Sous-agent Opus en worktree (`phase143-ui-1`). Essai Flycast et console : l'utilisateur (T006).
- Écarts assumés : cadre ordinaire au lieu de la plaque GC (texture GC) ; prix en boutique pour un joueur.
- `tools/extension.py` : `include`, mot à valeur brute, `@sym` des en-têtes propres, essai du talon sur toute la charge.
- Bilan : docs/248-interface-gc-1.md.

## 2026-12-12 — Phase 144 (speckit `143-zone-1`) : Temple et Vaisseau en aventure (Z1)

| Critère | Visé | Obtenu |
|---|---|---|
| État DC (T001) | cartes, placements, ennemis, musique | zone = étage hors défi ; `.dat` lu pour les étages 0..0x11 ; 6 ennemis de l'Ep1 avec ressources en 0x10/0x11 ; pas d'`o.dat`/`e.dat` VS ; aucune musique de zone ; aucune quête du disque ne va en 0x10/0x11 |
| Zones VR GC (T002) | faits seulement | ennemis et objets relevés ; `ruins02_00` GC = `map_vs02_02` DC à 46/49 salles ; le Vaisseau DC n'est que l'arène |
| Accès (T003) | voie la plus simple | quête hors ligne `zone144` générée par `tools/zone144.py` ; aucun patch de code ; musique par deux mots de données (option) |
| CDI (T004) | hors dépôt, contrôlé | `pso/scratch/p144/PSOV2_EP_zone144.cdi`, sha1 `61f58180…` ; script, placements, menu, musique relus ; 6 fichiers modifiés, 6 ajoutés |
| Compatibilité | demo142, relink A | `ext/demo142` même sha1 `698825e8…` ; relink A `cf11fa9e…` |

- Sous-agent Opus en worktree. Essai Flycast et console : l'utilisateur (T006, procédure dans docs/249 §6).
- `tools/cdi_iso.py --add` : enregistrement en fin de répertoire, données dans la marge de la piste.
- Le Temple du DC est en 30 morceaux de sol ; la quête reste dans le plus grand.
- Bilan : docs/249-zones-vr-1.md.

## 2026-12-12 — Phase 145 (speckit `144-ennemi-ep2-1`) : premier ennemi de l'épisode II (Z3)

| Critère | Visé | Obtenu |
|---|---|---|
| Choix (T001) | ennemi le plus simple, chiffres | Dolmolm/Dolmdarl 0xDD : 8 408 octets de code GC (le plus court de 11 candidats), parent `TObjEnePackBase` prouvé, NJ/NJM/GVM |
| Classe (T002) | C++ mwshc, création branchée | `ext/enemy145/dolmolm.cpp`, 7 808 octets + 448 de `.bss` ; vtable du Booma, 9 slots propres ; phases 10 (recul) et 11 (danse, retenue 6x2C) ; 2 mots : tables de création et de ressources de la zone 16 |
| Ressources (T003) | converties à la construction | `tools/enemy145.py` : GSL GC → BML DC 178 592 octets (2 NJ, 9 NJM, 4 PVM VQ) ; mouvement GC généré (`gc_move.cpp`) ; rien du disque dans le dépôt |
| Démonstration (T004) | quête, CDI hors dépôt, contrôles | quête `zone145` (15 Dolmolm/Dolmdarl au Vaisseau) ; `pso/scratch/p145/PSOV2_EP_enemy145.cdi` (sha1 `4eb2cd8f…`, reproductible) ; essai `qemu-sh4` 29/29 ; PNG des textures |
| Compatibilité | demo142, zone144, relink A | paquet demo142 `9737a99b…`, ui143 inchangé, CDI zone144 `61f58180…`, relink A `cf11fa9e…` |

- Sous-agent Opus en worktree (`phase145-enemy-1`). Essai Flycast et console : l'utilisateur (T006, docs/250 §7).
- Écarts : statistiques, nom, butin et sons du Gobooma/Gigobooma DC ; rendu du Dimenian sans le rappel par nœud GC.
- `tools/zone144.py` : classe `Quest` (défauts = quête 144) et `param6` des placements.
- Risque premier : mémoire du tas pendant la zone 16 (229 Ko décompressés).
- Bilan : docs/250-ennemi-ep2-1.md.

## 2026-12-12 — Phase 146 (speckit `145-arme-gc-1`) : première arme GC (O1)

| Critère | Visé | Obtenu |
|---|---|---|
| Choix argumenté (T001) | modèle `.nj`, type DC existant, sans code GC | DARK BRIDGE (classe GC 0x9F, canne) : seule arme des 7 `.nj` absente du DC ; variante 7 du groupe 0x0B (`TItemWpnRod`) |
| Chemin DC et limites | PMT, modèle, texte, création | modèle = groupe − 1 ; place de 0x1C00 ; nombres de fichiers AFS en dur ; étoiles ≤ 0x214 ; collection 8 de 0x215 ; tampon PMT 0x6800 suffisant |
| Données générées (T002) | rien de versionné | `tools/weapon146.py` : ItemPMT (567/567 objets DC identiques), modèle NJ (158 triangles = GC), texture VQ, textes 5 langues |
| Patchs | par l'extension | `ext/weapon146/` : 3 fonctions de preuve (détours) + 5 mots ; charge de 1 088 octets |
| Obtention hors ligne (T003) | le plus simple | boutique d'armes (32 000 mésètes) |
| CDI hors dépôt | contrôlé sans émulateur | `pso/scratch/p146/PSOV2_EP_weapon146.cdi`, sha1 `5c62518f…` ; variante `_mst0` `21506714…` ; `check` OK |
| Compatibilité | demo142, zone144, relink A | paquet `9737a99b…`, CDI `61f58180…`, relink `cf11fa9e…` inchangés ; `extension.py`, `cdi_iso.py`, `zone144.py` non modifiés |

- Sous-agent Opus en worktree (`phase146-weapon-1`). Essai Flycast et console : l'utilisateur (T005, docs/251 §7).
- Les AFS gardent leur taille : la zone d'index de 0x80000 raccourcit, les entrées descendent.
- Piège : 9 entrées de texte DC pointent dans les tableaux ; `TextSet` de pso-v2-ep2 ne les recale pas (corrigé dans l'outil).
- Bilan : docs/251-arme-gc-1.md.

## 2026-12-12 — Phase 147 (speckit `146-pointeurs-1`) : table des pointeurs (L4) et place sur le CD-R

| Critère | Visé | Obtenu |
|---|---|---|
| Classement (T001) | chaque mot 8C… classé, 0 non classé | 136 185 mots : 135 236 P, 949 N, 0 non classé ; `tools/pointers.py`, `symbols/pointers.csv` (1,6 Mo, suites compactées) |
| Sources | chiffrées | reloc 89 474, vtable 31 405, cible 8 739, type 2 884, pool 847, saut 30, autres 177 ; à la main 2 625 (7 familles, 8 blobs binaires) |
| Contre-épreuve (T002) | vidage vierge | 13 198 mots modifiables : 0 désaccord (3 P changés, encore des pointeurs) |
| API `refs` | `area_table`, `enemy_create_tables` | 3 et 6 mots de pool relogés ; `quest_floor_maps` 8 |
| Place sur le CD-R (T003) | des milliers de secteurs, démarrage intact | 56 289 secteurs libres en piste 1 (`DUMMY.TXT` de bourrage, film réduit à 256 secteurs, tailles attendues réécrites) |
| CDI hors dépôt | sha1 | `pso/scratch/p147/PSOV2_EP_space147.cdi`, `8e46096c…` (deux fois) |
| Compatibilité | 142–146 identiques sans option | demo142 `9737a99b…`, zone144 `61f58180…`, enemy145 `4eb2cd8f…`, weapon146 `5c62518f…`, relink `cf11fa9e…` |

- Sous-agent Opus en worktree (`phase147-ptr-1`). Essai Flycast : l'utilisateur (T005, docs/252 §3.5).
- Le type `u32` des globales « bloc » ne prouve rien : 2 000 mots de tables de fonctions y étaient typés `u32`.
- Le film et 125 autres fichiers sont dans la piste 1 ; le jeu ne contrôle la taille du film que pour une marque serveur.
- Bilan : docs/252-pointeurs-1.md.

## 2026-12-12 — Phase 148 (speckit `147-zones-19-1`) : zones au-delà de 18 (Z2), déplacement ciblé (L5)

| Critère | Visé | Obtenu |
|---|---|---|
| Inventaire (T001) | tout ce que la zone ou l'étage indexe, avec références | `symbols/zone-floor-index.csv` (250 lignes) : 17 tables de zone (refs `pointers.py`), 3 fichiers, 11 tableaux d'étage, 53 bornes + 78 switch de zone, 42 bornes + 45 boucles d'étage |
| Conception | une zone de plus, sans casser les 18 | étages gardés à 18 (comme le GC) ; une quête associe l'étage 0x11 à la zone 0x12 (F80D recompilé, `quest_floor_maps_active` = 2) |
| Outil L5 (T002) | table déplacée, toutes références réécrites, bornes | `tools/relocate.py` : 15 tables copiées dans l'extension, 39/39 références relues, 5 bornes, 0 mot P restant sur les anciennes tables, aucune autre différence avec le relink A ; essai `.bss` (`quest_floor_maps` à 19 : 8/8) |
| Zone 0x12 (T003) | copie de la Forêt 1 ou du Temple | Temple (quête de la phase 144 reprise, pas de portes ni clés) ; `qemu-sh4` : zones 0..0x11 identiques au relink A, zone 0x12 = zone 0x11 sur 6 fonctions |
| CDI hors dépôt | sha1, relu | `pso/scratch/p148/PSOV2_EP_zones148.cdi`, `20496674…` (deux fois) ; 1 713 fichiers identiques au CDI d'origine |
| Compatibilité | 142–147 identiques sans option | demo142 `9737a99b…`, zone144 `61f58180…`, enemy145 `4eb2cd8f…`, weapon146 `5c62518f…`, space147 `8e46096c…`, relink `cf11fa9e…` |

- Sous-agent Opus en worktree (`phase148-zones19`). Essai Flycast et console : l'utilisateur (T005, docs/253 §5).
- Piège : le mot 8C2FA348 d'`ext/enemy145` est dans `enemy_create_tables` ; `relocate.py` refuse ce mélange.
- Bilan : docs/253-zones-19-1.md.

## 2026-12-12 — Phase 149 (speckit `148-gdi-1`) : image GDI (GD-ROM) comme sortie de référence

| Critère | Visé | Obtenu |
|---|---|---|
| Format (T001) | GDI et GD-ROM établis et vérifiés | 12 GDI de la machine : piste 3 en 45000, 504 150 secteurs, données jusqu'à 548 999 (8/8 à trois pistes) ; GD-ROM PAL de PSO Ver.2 comme référence |
| `1ST_READ.BIN`, IP.BIN | brouillé ou non ; IP.BIN pour GD | en clair ; IP.BIN avec routine de rebrouillage (+0x61A0) → saut AC010000 rétabli, TOC nettoyée |
| Lecture par secteur | vérifiée dans le code | seul gdFs : `gdg_fs_pvd` = 0x19ACE (CD-R) dans 6 programmes → 0xB06E (mesuré contre le PAL) |
| Outil (T002) | GDI complet, relu | `tools/gdi_build.py` : ISO reconstruite, 1 839 fichiers identiques + 6 avec les mots GD-ROM ; 0 secteur faux (et 0 sur les 511 k du GD-ROM PAL) ; `isoinfo` d'accord |
| Place | chiffrée | 156 727 secteurs libres (321 Mo) ; 212 866 (436 Mo) avec `--free-dummy --sfd-keep 256` |
| Outils (T003) | `--gdi` partout, CDI inchangés | 6 outils, 8 essais OK ; demo142 `9737a99b…`, zone144 `61f58180…`, enemy145 `4eb2cd8f…`, weapon146 `5c62518f…`, space147 `8e46096c…`, zones148 `20496674…`, relink `cf11fa9e…` |
| GDI (T004) | base et démonstration hors dépôt | `pso/scratch/p149/base/` (`b7a56546…`), `demo/` (`0a84b6ea…`) |

- Sous-agent Opus en worktree (`phase149-gdi-1`). Essai Flycast et GDEMU : l'utilisateur (T006, docs/254 §5).
- Piège : un GDI fait de la piste du CD-R telle quelle ne démarrerait pas (IP.BIN et `gdg_fs_pvd` du CD-R).
- Le GD-ROM PAL de la machine (`~/disques/234/`) donne la piste 3 d'un disque d'origine (non exploité ici).
- Bilan : docs/254-gdi-1.md.

## 2026-12-12 — Déplacement de la modification du jeu vers pso-v2-ep2

Demande de l'utilisateur : « J'aimerais que toute la partie import de l'épisode 2 soit dans un autre dépôt [...]
Decomp reste dédié à la décompilation du jeu. »
- Déplacés dans `../pso-v2-ep2` : outils `cdi_iso`, `cdi_patch`, `make_patch`, `extension` (+ `ext_stub.s`),
  `zone144`, `enemy145`, `weapon146`, `relocate`, `zone148`, `gdi_build` (→ `tools/dc/`), `ext/`,
  `symbols/zone-floor-index.csv` (→ `analysis/`), docs 244, 245, 247–251, 253, 254 et la partie disque de 252
  (→ `docs/dc/`), specs des phases 140 et 142–149. L'historique reste ici (git).
- Restent ici : relink A (`tools/relink.py`, `tools/relink.sh`, docs/246) et table des pointeurs
  (`tools/pointers.py`, `symbols/pointers.csv`, docs/252 sans la partie disque).
- Contrôle : toutes les images refaites depuis pso-v2-ep2 gardent leur sha1 (voir le journal de pso-v2-ep2) ;
  relink A `cf11fa9e…` identique.
- Règle « Périmètre » ajoutée aux décisions de l'utilisateur (CLAUDE.md).

## 2026-12-19 et 2026-12-20 — Faits reversés depuis pso-v2-ep2 (docs/arch)

Documentation seulement, aucun code. Entrée écrite le 2026-12-20 pour les trois commits.
- `cb846421` : corrections mesurées par les invariants de la phase 160 de pso-v2-ep2 (ses docs 270, 272, 273, 274).
  Le test d'écriture de 6x0A est signé ; effets d'armes et tirages au sort (34-combat) ; la recherche du sol rend le
  dernier de la liste, pas le plus proche (35-cartes) ; `thread_stg` ne survit pas au changement d'étage (36-quetes).
- `125858d5` : nouveau `docs/arch/38-pnj-equipiers.md`, comportement des PNJ équipiers (`TNpcPlayer`), à la demande de
  l'utilisateur. Lecture du code, sans essai en jeu.
- `16bbca8c` : correction du 38. L'objet 03 06 est l'antidote, pas un atomiseur ; l'atomiseur lunaire est 03 04 (6x33).
  Un PNJ ne ranime personne.
