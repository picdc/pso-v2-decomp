# 217 : tables de saut et corps tronqués, lot 1 (phase 113)

_Sous-agent outilleur de `specs/112-jumptables-1/` (US1, US2, US3). Worktree `phase113-1`. 2026-12-05._

## Bilan

- 499 tables de saut recensées dans `game_text` depuis l'image seule (`tools/jump_tables.py`,
  `symbols/jump-tables.csv`), bornes lues dans le code pour toutes.
- Après application (`ApplyJumpTables.java`) : 59 corps de fonctions prouvées allongés, +17 940 octets
  de code dans `functions.csv` ; plus aucune fonction à `switch` tronquée sauf 8C048F80 (faux début
  nommé, §5). Il reste 3 corps plus courts que le code atteint (106 octets).
- Une fois le corps corrigé, le décompilateur retrouve seul 495 des 499 tables ; un override n'est posé
  que pour 3 (les trois `word_select_build_text_*`, dont le C passe de ~29 à ~600 lignes). La dernière,
  dans `TLobbyBall_render`, reste sans `switch` dans le C (§6).
- US3 : les trois exemples de la phase 112 ne sont pas tronqués ; un faux début SHC supprimé
  (`FUN_8c239868`, P1.23).
- Passes : 0 décompilation en échec, 0 contradiction, `gen_sources --check` OK, point fixe (§4).

## 1. Mesure : quelles fonctions sont vraiment tronquées ?

Le constat de la phase 112 (572 fonctions, ~149 Ko) compare la taille d'une preuve à la taille de
`functions.csv`. Ces deux tailles ne mesurent pas la même chose :

- `mw_compare.py` donne la taille de l'objet recompilé : code, pools de littéraux, tables de saut et
  rembourrage, jusqu'à la fonction suivante ;
- `functions.csv` donne le nombre d'adresses du corps Ghidra (`getBody().getNumAddresses()`) : le
  code seul, sans pools ni tables.

L'écart est donc toujours positif, même pour un corps complet. Exemples de la phase 112 : 8C117590
(`draw_panel`), 8C1C7C74 et 8C169254 ont un corps Ghidra **complet** (1 956, 860 et 672 octets) : le
reste de leur étendue prouvée n'est que du pool et du rembourrage. Les « queues » de docs/216-lot2
étaient déjà dans le corps ; leur code est d'ailleurs dans `build/decomp` (boucle de 8C117D04 relue).

Mesure retenue ici (script de brouillon, pas versionné) : le **code atteint** depuis l'entrée d'une
fonction prouvée, dans l'étendue de sa preuve, en suivant les branchements, les retours d'appel, les
sauts longs `mov.l lit,rN ; jmp @rN` dont la cible est dans l'étendue, et les tables de
`symbols/jump-tables.csv`. Une fonction est tronquée quand ce code dépasse son corps Ghidra.

| Mesure (14 929 fonctions prouvées) | Avant | Après |
|---|---:|---:|
| Corps plus court que le code atteint | 62 fonctions, 18 082 octets | 3 fonctions, 106 octets |
| dont écart d'au moins 64 octets | 28 fonctions, 17 152 octets | 1 fonction, 102 octets (8C048F80) |
| dont fonctions à `switch` | 59 | 1 (8C048F80, hors table : §5) |
| Écart preuve − corps d'au moins 64 octets (mesure de la phase 112, pools compris) | 1 939 (283 748 octets) | 1 924 (265 222 octets) |

Contrôle de la mesure : dans les étendues prouvées, les mots ni atteints, ni lus comme pool ou table, ni
rembourrage font 5 964 octets sur 296 fonctions, surtout SHC (données d'objet après le code,
`dhc_get_mac_address` 8C1FA5B8 : table de pointeurs) ; aucun bloc de code oublié dans le cœur mwshc.

## 2. Étude des motifs (US1)

Recensement de l'image seule, `game_text` (8C010000-8C26C140), par `tools/jump_tables.py` :

| Motif | Sauts | Dans les fonctions tronquées |
|---|---:|---:|
| `mova T,r0 ; mov.l @(r0,rI),r0 ; jmp @r0` (mwshc, table de mots absolus, P7.1) | 479 | 66 |
| même forme, saut par r1 (`mov.l @(r0,rI),r1 ; jmp @r1`) | 18 | 0 |
| `mova T,r0 ; mov.w @(r0,rI),r0 ; braf r0` (SHC, demi-mots relatifs à braf + 4) | 2 | 0 |
| **Total** | **499** | **66** (59 fonctions) |

- **Borne** : lue dans le code pour les 499 tables. Bornes signées (`cmp/gt` ou `cmp/ge`, puis `cmp/pz`)
  pour 435 ; non signées (`cmp/hi`/`cmp/hs`, `extu.b` avant) pour 64. L'indice est décalé (`sub` d'une
  constante ou `add #-k`) pour 90 tables dont le premier cas n'est pas 0 ; la table commence alors
  quand même au cas le plus bas (`low` = 0 partout). Le défaut est souvent atteint par une condition
  inversée et un `bra` (saut long : `bf L ; bra défaut ; nop ; L:`), ce qui oblige à suivre les chemins
  et non une fenêtre linéaire.
- **Taille** : de 5 à 54 entrées (médiane 8) ; 4 848 entrées, 3 486 cibles distinctes. Pour chaque
  table, le nombre d'entrées de la borne est égal à la lecture « jusqu'au premier cas » (les cas suivent
  la table) : 499 sur 499.
- **Cibles** : toutes dans `game_text`, paires, hors de la table, décodables jusqu'à une fin ; aucune
  n'est un début de fonction ni un prologue (`sts.l pr`).
- **Autres sauts indirects** de `game_text` (non retenus) : appels terminaux `mov.l lit,r0 ; jmp @r0`,
  appels virtuels terminaux (`mov.l @(r0,rN)` sur une vtable, `add r0,r2 ; mov.l @r2,r0 ; jmp @r0`),
  table de pointeurs de fonctions hors du code (P9.162, sans `mova`), et faux sauts dans les pools.
  Les 49 avertissements « Could not recover jumptable » du jeu qui ne sont pas des tables recensées
  sont de cette sorte : ce ne sont pas des `switch`.
- **Pourquoi l'analyse échoue** sur 66 des 499 tables et pas sur les autres : non établi. Les tables
  en échec sont un peu plus courtes (médiane 5 entrées contre 9), mais les deux groupes ont les mêmes
  formes de borne et le même délai (`nop`).
- **SDK** (hors mission, `sdk_text`) : 25 tables `half` (SHC), lues de même avec la borne du code ; non
  appliquées.

## 3. Outil (US1) et script Ghidra (US2)

### `tools/jump_tables.py` → `symbols/jump-tables.csv`

- **Entrée** : `build/baserom.bin` et le bloc `game_text` de `symbols/memory-map.csv`, rien d'autre
  (ni `functions.csv`, ni Ghidra). Sortie triée par adresse ; même sortie à chaque exécution.
- **Reconnaissance** : chaque `jmp @rJ` ou `braf rJ` de `game_text` (pas de 2 octets) précédé, en ligne
  droite et à 6 instructions au plus, de `mov.x @(r0,rI),rJ` puis de `mova T,r0` (r0 non réécrit
  entre les deux). Le format vient du chargement (`mov.l` → `word`, `mov.w` → `half`, `mov.b` →
  `byte`) ; `jmp` exige `word`, `braf` exige `half` ou `byte`.
- **Borne** : chemins qui mènent au chargement, remontés depuis lui (repli, retour d'appel, `bt`/`bf`/
  `bra` dont la cible est sur le chemin ; un mot de pool `8C……` ou un branchement au délai invalide
  n'est pas une source), puis simulés dans l'ordre : constantes, copies, `add #imm`, `add`/`sub` d'un
  registre constant, décalages ; une comparaison à une constante dont le sens du branchement est connu
  borne la valeur. Union sur les chemins. Colonne `bound` = `code` ; sinon `scan` (lecture jusqu'au
  premier cas, `probable`) : aucun cas dans l'image.
- **Garde-fous** : saut, délai et séquence décodables, délai qui n'est pas un branchement ; table de
  mots alignée sur 4 ; cibles dans `game_text`, paires, hors de la table, décodables linéairement jusqu'à
  une fin et son délai sans mot nul ni entrée dans la table ; borne de 1 à 1 024 entrées.
- **Colonnes** : `jump,table,format,entries,low,bound,targets,provenance,confidence,note` ; cibles dans
  l'ordre de la table, doublons gardés, séparées par des espaces. 499 lignes, toutes `image`/`certain`.
- **`--check`** (dans `tools/rebuild.sh`, après `function_bounds.py --check`) : régénère en mémoire,
  compare au CSV, puis relit chaque ligne depuis l'image. ~1,2 s.

### `tools/ghidra/ApplyJumpTables.java`

Post-script de la passe `-noanalysis` de `tools/rebuild.sh`, juste après `ApplyBounds.java … post` :
l'analyse automatique est finie, rien n'est encore nommé, typé ni exporté.

1. La table reste des données : ses octets non définis deviennent des pointeurs (`word`) ou des mots
   16/8 bits ; une table recouverte par du code est signalée et la ligne écartée.
2. Chaque cible est désassemblée (seuls des octets non définis ; jamais de données définies).
3. Une référence `COMPUTED_JUMP` va du saut à chaque cible ; un renvoi de flot posé sur le saut est
   annulé.
4. Le corps de la fonction qui contient le saut est recalculé (`CreateFunctionCmd.fixupFunctionBody`),
   en boucle tant qu'un saut nouvellement atteint (`switch` dans un cas d'un autre) n'est pas couvert.
5. Décompilateur (pas au premier appel) : chaque fonction qui porte une ligne est décompilée sans
   override de table. Pour un saut dont le décompilateur ne retrouve pas la table, un override
   (`JumpTable.writeOverride`, cas distincts, comme `SwitchOverride.java` de Ghidra) est posé, un saut à
   la fois ; s'il fait échouer la décompilation, il est retiré.

Trois appels dans la même passe (second argument) :

- `bornes`, juste après `ApplyBounds … post` : étapes 1 à 4. 129 sauts ne sont pas encore dans une
  fonction (méthodes créées ensuite par `ApplyVtables`, `ApplyFunctionNames`…) ; ils gardent leurs
  références et leurs cibles désassemblées.
- `noms`, après `ApplyFunctionNames` et avant `ApplyTypes` : étapes 1 à 5 pour tous les sauts.
- `verif`, après `ApplyIndirectFpscr` et juste avant `ExportFunctions` : étape 5 de nouveau, avec les
  types et conventions définitifs, pour que les overrides valent pour ce qu'exporte `ExportDecomp`.

Pourquoi pas un override partout : avec un override sur les 499 tables, Ghidra 12.1.2 meurt
(« Decompiler process died ») sur 6 fonctions (8C06C5D8, 8C06E1EC, 8C16556C, 8C169704, 8C1DE7FC,
8C24154C) dont il retrouve seul le `switch` sans override. Sans aucun override, il ne retrouve pas la
table de 8C20E8B4 (et de ses deux sœurs). Le choix par décompilation est déterministe (même programme,
mêmes options) ; à la dernière passe : 3 overrides posés, 495 tables retrouvées seules, 1 override
retiré : 8C241816 (`TLobbyBall_render` 8C24154C). Pour celle-ci, le décompilateur s'arrête sur
« Exceeded maximum restarts with more pending » et ne sort pas le `switch`, avec ou sans override (même
texte qu'avant la phase) ; avec override, il meurt. Reste ouvert (§6).

`ApplyIndirectFpscr.java` retirait tous les symboles du namespace « override » d'une fonction, donc
aussi les overrides de table. Il ne retire plus que les siens (`prt<addr>`, appels indirects).

Le script ne crée, ne supprime ni ne renomme aucune fonction. Il imprime `ApplyJumpTables(<appel>): …`
(grep de `tools/rebuild.sh`).

### Bornes (US3) : `tools/function_bounds.py`

La règle `thunk` (faux début : cible du `bra` d'entrée, rotation de boucle) écartait une cible qui suit
une fin de fonction. Elle l'accepte maintenant quand un branchement conditionnel placé dans les
256 octets après la cible revient à l'entrée + 4 (P1.23). Une ligne nouvelle : `8C239868,delete`
(`FUN_8c239868` dans `waveMail_strncmp`). `--check` vérifie la même condition.

## 4. Passes (contrôle)

Ghidra 12.1.2, `tools/rebuild.sh` du worktree sous `systemd-inhibit --what=sleep:idle`, une passe à la fois.

| Passe | Code | Résultat |
|---|---|---|
| 1 | overrides partout, effacés par `ApplyIndirectFpscr` | 0 échec ; corps corrigés sauf 8C1E7DF8 (méthode créée après l'appel unique) |
| 2 | + appel `noms`, `ApplyIndirectFpscr` corrigé | **6 décompilations en échec** (overrides, §3), EXIT 1 |
| 3 | code final (overrides choisis par décompilation, appel `verif`) | EXIT 0 ; 20 031 décompilées, 0 échec ; `check_types` OK ; `gen_sources --check` OK ; 0 contradiction ; preuves : 1 380 fichiers, 0 échec |
| 4 | code final | mêmes critères, EXIT 0 |
| 5 | code final | mêmes critères, EXIT 0 ; `build/decomp` identique à la passe 4 |

md5 de `symbols/` hors `coverage-history.csv` : passe 3 `26e3a0c03d94c3dff82335c90c15f8f6`, passes 4 et 5
`a6d57b943da240b41149f6e62c567693` (point fixe). La passe 3 diffère d'une ligne de `field-names.csv` et
de `class-fields.csv` : l'exemple de C de `TWindowKeyBoardBase_set_default_input_mode` 8C1E2744 y est
tiré du `build/decomp` de la passe précédente (passe 2, override sur toutes les tables) ; une passe de
retard, revenue à la valeur d'avant la phase en passe 4. `build/decomp/8C06xxxx.c` change d'une ligne
entre les passes 3 et 4 (TBoss1Dragon, `DAT_8c29018c` : oscillation connue de l'export).

Couverture (passe 3) : `functions` 20 031 (20 032 avant, `FUN_8c239868` supprimée) ; octets de code
2 602 180 (2 584 240 avant) ; `matched_bytes_pct` 98,29 (98,28) ; `shc_matched` 1 041/1 174 (inchangé) ;
`shc_matched_bytes_pct` 73,91 (73,88). Les deux pourcentages montent parce que le dénominateur (octets
des corps) et le numérateur (corps des fonctions prouvées) gagnent les mêmes octets.

Avertissements de `build/decomp` (avant → après) : « Could not recover jumptable » 145 → 142, « Treating
indirect jump as call » 146 → 143, « Switch is manually overridden » 0 → 3. Les 140 adresses restantes de
« Could not recover » ne sont pas des tables recensées (§2). Le C ne change que pour 4 fonctions
(8C20D7D0, 8C20E8B4, 8C20FAD8, 8C23984C) ; pour les 55 autres, seule la taille de l'en-tête change.

## 5. Corps tronqués sans table (US3)

Les ~190 « corps tronqués sans saut indirect » du constat viennent de la mesure (pools comptés, §1). Avec
la mesure du code atteint, il n'en reste que trois avant la phase, aucun d'au moins 64 octets :

| Fonction | Corps | Code atteint | Cause | Suite |
|---|---:|---:|---|---|
| 8C23984C `waveMail_strncmp` (SHC) | 4 | 40 | faux début `FUN_8c239868` : test de boucle placé après un `rts` du corps (P1.23) | corrigé : ligne `delete` de `function-bounds.csv` |
| 8C18EA40 `__throw` (runtime) | 74 | 76 | `jmp @r0` suivi d'un mot `0x0000` en délai (assembleur) : Ghidra n'en fait pas une instruction | laissé (2 octets, donnée) |
| 8C18EC4C `__ptmf_scall` (runtime) | 22 | 24 | même cas (`jmp @r3 ; .word 0`) | laissé |

Les trois exemples de la mission :

- **8C117590** `TFogEditor_draw_panel` : corps de 1 956 octets = code atteint (1 956). Les 884 octets
  d'écart sont des pools et du rembourrage ; la boucle de 8C117D04 (ses trois appels virtuels +0x18 et
  +0x1C par ligne) est dans `build/decomp`. Pas tronqué.
- **8C1C7C74** `item_get_display_name` : 860 = 860. Pas tronqué.
- **8C169254** `photon_chain_register_blast` : 672 = 672. Pas tronqué.

Docs/216-lot2 (§1) notait déjà que la cause de « l'arrêt » de ces trois fonctions n'était pas établie :
il n'y a pas d'arrêt.

Reste à part : **8C048F80** `TObjAction_receive_player_attack` (switch, 6 168 octets prouvés) garde
102 octets hors de son corps. Ils forment la fonction nommée `TObjAction_receive_player_attack_tail`
(8C04A718), un faux début de la règle `pool` de `function_bounds.py` (cible d'un saut long
`mov.l lit,r2 ; jmp @r2` interne à la fonction) ; la preuve `units/TObjAction_8C043774.cpp` la compte dans
8C048F80 (« fragment 8C04A718 compris »). La corriger supprimerait une fonction nommée : hors des
règles de l'outil (seules les `FUN_` sont supprimées), laissé à l'agent principal (§6).

## 6. Points à vérifier

- **8C04A718** `TObjAction_receive_player_attack_tail` : faux début (règle `pool`), compté par la preuve
  dans 8C048F80. Supprimer cette fonction nommée (ligne `delete` et nom) est une décision de l'agent
  principal.
- **8C241816** (`TLobbyBall_render`) : `switch` absent du C (« Exceeded maximum restarts »), override
  mortel pour le décompilateur. Corps complet dans `functions.csv`.
- **Décompilateur 12.1.2** : la mort sur un override qui recouvre une table qu'il retrouve seul n'est pas
  expliquée (6 fonctions, tables de 4 à 9 cas, flottants pour 8C169704). Le choix « override seulement
  si besoin » la contourne ; à revoir si une autre version de Ghidra devient la référence.
- **Consigne « avant le nommage »** : le script est appelé aussi après les scripts de nommage et à la
  fin, car 129 sauts sont dans des fonctions créées par eux, et parce que les overrides doivent valoir
  pour les types définitifs. Les tables, cibles et références sont posées dès le premier appel.
- **`ApplyIndirectFpscr.java`** modifié (ne retire plus que les `prt…`) : à relire.
- **Règle `thunk`** de `function_bounds.py` : nouvelle exception (P1.23), une seule ligne produite.
- **Bornes non signées** : `cmp/hs`/`cmp/hi` avec T vrai lus comme borne basse ; les 64 tables non
  signées ont toutes un nombre d'entrées égal à la lecture jusqu'au premier cas.
- **Mesure de la phase 112** (572 / 382) : faussée par les pools (§1) ; ne pas la réutiliser.
- **SDK** : 25 tables `half` de `sdk_text` non recensées dans le CSV (hors mission).
- **`coverage-history.csv`** : réécrit par les passes, à ne pas versionner. `README.md` est réécrit par
  la passe (tableau de mesure).

## 7. Auto-contrôle

20 lignes de `symbols/jump-tables.csv` tirées au hasard (graine 2026) : 8C06A532, 8C0EF4E2, 8C14E24A,
8C24F0DA, 8C152E06, 8C1A411E, 8C2116D8, 8C068616, 8C214024, 8C094E56, 8C21A62A, 8C18CF22, 8C194744,
8C16DD62, 8C13BFBA, 8C1EC1BC, 8C183902, 8C165F7A, 8C20C8E6, 8C1DF6C4. Pour chacune, borne et premières
cibles relues dans le désassemblage `sh-elf-objdump` de l'image : 20/20 conformes. Pour les 4 fonctions
dont le C change, les trois `word_select_build_text_*` ont un premier `switch` à 6 cas, comme leur
table ; 8C23984C n'a pas de table.
