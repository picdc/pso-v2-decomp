# 218 : tables de saut, suite, lot 1 (phase 114)

_Sous-agent outilleur de `specs/113-jumptables-2/` (US1 à US4). Worktree `phase114-1`. 2026-12-05._

## Bilan

- **US1** : le faux début 8C04A718 `TObjAction_receive_player_attack_tail` est supprimé par une règle
  générale de `tools/function_bounds.py` (règle `tail`, P1.24), pas par une exception à la main. Son
  nom est retiré de `symbols/analysis-names.csv`. 8C048F80 reprend ses 102 octets (4 566 → 4 668). Aucun
  autre début non prouvé dans une étendue prouvée.
- **US2** : `tools/jump_tables.py` lit aussi `sdk_text` : 25 tables `half` (SHC) de plus, toutes
  bornées par le code ; aucune table `word` ni `byte` dans le SDK. 524 lignes. `ApplyJumpTables.java`
  les applique sans changement. Effet : 4 corps du SDK allongés (+452 octets) ; le C ne change que par
  des étiquettes (les `switch` y étaient déjà).
- **US3** : cause trouvée. `DreamcastRE.java` (dc-re-ghidra) marque constante la donnée
  `DAT_8c527f10` de `data_bss` ; le décompilateur lit l'indice du `switch` dans l'image et garde le
  seul cas 0 (P1.25). Non corrigé : la correction générale touche ~47 autres fonctions. Documenté (§3).
- **US4** : `tools/check_bodies.py` (versionné), branché dans `tools/rebuild.sh` après
  `check_proofs_symbols`. Restes admis : `symbols/body-exceptions.csv` (une ligne, `__throw`). 0,5 s.
- Passes : 0 décompilation en échec, `check_types` OK, `gen_sources --check` OK, 0 contradiction,
  preuves sans échec, `check_bodies --check` OK ; point fixe (§5).

## 1. US1 : faux début 8C04A718

### Constat

```text
8c04919e: mov.l lit(8C04A718),r2 ; jmp @r2 ; nop     ! cas du switch (indice > 13)
8c0491ae: mov.l lit(8C04A718),r2 ; jmp @r2 ; nop     ! cas du switch (indice < 1)
8c04a70e: bra 8c04a71a ; nop ; .word 0 ; .long 0x84   ! fin d'un autre cas, puis pool
8c04a718: fldi0 fr14
8c04a71a: tst r12,r12 ; … ; add #56,r15 ; lds.l @r15+,pr ; mov.l @r15+,r9 … ; rts ; fmov @r15+,fr15
```

La cible n'est atteinte que par deux sauts longs du même `switch`. Son code dépile `pr`, r9 à r14 et
fr14/fr15 sans rien empiler : c'est l'épilogue de 8C048F80. La règle `pool` (pointeur de pool après
une fin de fonction) en faisait une fonction ; la note d'`analysis-names.csv` disait déjà « queue
partagee ».

### Règle `tail` (`function_bounds.py`)

- Cible d'un littéral de pool de `game_text` chargé seulement pour un `jmp` (ni `jsr`, ni argument),
  non prouvée, après une fin de fonction, dont le décodage linéaire (`entry_problem`, P1.2) dépile sans
  empiler (`lds.l @r15+,pr sans sts.l pr` ou `depilement sans empilement`).
- Ligne produite : `delete`, note `faux debut: queue partagee …`. Elle remplace la ligne `create`
  collante de la même adresse (seule exception à la règle « les lignes existantes gagnent »).
- `--check` refuse une ligne `pointeur de pool` qui passe la règle `tail`, et une ligne `tail` dont la
  condition ne tient plus. L'exception « faux début précédé d'une fin de fonction » ne vaut pas pour
  elle (la cible suit un pool, par construction).
- Mesure : parmi les 2 316 lignes, la règle `pool` en avait 390 ; 5 n'ont que des `jmp`. Seule 8C04A718
  dépile sans empiler ; les 4 autres (`photon_gauge_add_chain` 8C184FF0, `photon_gauge_subtract`
  8C185080, `mdm_scif_finish` 8C205948, `ssl_init_stub` 8C2301BC) sont des entrées plausibles
  (appels terminaux) et restent.
- `proof_starts()` est mis en cache (la règle l'appelle par cible ; sans cache, 55 s au lieu de 2 s).
- Ghidra : `ApplyBounds post` supprime la fonction (`faux debuts supprimes 10` au lieu de 9) ; le corps
  de 8C048F80 passe à 4 668 octets. Le décompilateur ne retrouve plus seul la table de 8C048F80 ;
  `ApplyJumpTables` y pose un override (4 au lieu de 3). Le C de 8C048F80 contient la fin commune
  (`damage_to_level_ratio`, `battle_record_attack_damage`) ; plus de fonction à `unaff_r13`.

### Nom

La ligne `8C04A718,TObjAction_receive_player_attack_tail,analysis,probable,…` est retirée
d'`analysis-names.csv` (et donc de `function-names.csv` à la passe). Garder la ligne aurait fait
recréer la fonction par `name_functions.py` (fonction absente de Ghidra). Sa note est reprise ici :
« pas de prologue: queue partagee atteinte par jmp depuis TObjAction_receive_player_attack (pool
8C04919E / 8C0491AE); si r12 nul slot +0x14C(0); attaquant de type +0x308 == 1: damage_to_level_ratio
puis slot +0x150 (charge du photon blast); battle_record_attack_damage; rend fr14 (degats) ».
`check_proofs_symbols` : 0 contradiction (aucune preuve ne cite ce nom).

### Autres faux débuts

`check_bodies.py` (§4) cherche tout début de `functions.csv` strictement dans l'étendue d'une
fonction prouvée et non prouvé lui-même : 1 avant (8C04A718), 0 après, sur 14 944 fonctions prouvées.

## 2. US2 : tables du SDK

- `TEXT_BLOCKS = ("game_text", "sdk_text")` : les blocs `sdk_text` de `memory-map.csv` (découpés par
  les mots `sdk_text_varN`) sont balayés comme `game_text`, avec les mêmes gardes et le même `--check`
  (2,2 s). Les 499 lignes du jeu sont inchangées.
- 25 tables `half` (`mova ; mov.w @(r0,rI),r0 ; braf r0`), de 12 à 68 entrées ; borne lue dans le code
  pour les 25 (`cmp/hs` non signé, souvent après `extu.b`/`extu.w` ou `add #-k`). 0 rejet.
- Les 4 autres `braf` de `sdk_text` non reconnus (8C401BC0, 8C406048, 8C407458, 8C40747A) sont des mots
  de données (pointeurs, tables d'octets).
- Application (passe 1) : `ApplyJumpTables(noms)` : 519 tables retrouvées seules par le décompilateur
  sur 524 en fin de passe (`verif`), 4 overrides, 1 retiré (8C241816, §3).

| Fonction SDK | Corps avant | Corps après |
|---|---:|---:|
| 8C3C80A0 `kmProcessVertexRenderState` | 1 168 | 1 288 |
| 8C3C8F20 `kmChangeContextSRCBlendMode` | 44 | 170 |
| 8C3C9040 `kmChangeContextDSTBlendMode` | 44 | 170 |
| 8C3FCC10 `_transmit_frame__Fv` | 78 | 158 |

Les 21 autres tables étaient déjà suivies par l'analyse. Le C de ces quatre fonctions avait déjà son
`switch` (le décompilateur suit la table lui-même) ; seules les étiquettes changent
(`code_r0x8c3c823a` → `LAB_8c3c823a`). Aucune fonction SDK n'est prouvée : pas d'effet sur
`matched`.

## 3. US3 : `TLobbyBall_render` 8C24154C

### Cause

- L'indice du `switch` est lu en 8C527F14 (`mov.l lit(8C527ECC),r0 ; add #72,r0 ; mov.w @r0,r0`) ; la
  preuve (`units/TLobbyGoal.cpp`) l'écrit `lobby_ball_params.kind`, cas 0, 1, 2, 3 et 6.
- Dans le projet Ghidra, la donnée qui couvre 8C527F14 est `DAT_8c527f10` (`undefined8`), de
  mutabilité **CONSTANT**. C'est `DreamcastRE.java` (dc-re-ghidra, `markReadOnlyAsConstant`) qui la
  pose : toute donnée dont les références sont toutes des lectures. Ces variables sont écrites par base
  + décalage (`TAreaClock_run_task` recopie un jeu de paramètres vers 8C527ECC) : aucune référence
  d'écriture directe.
- Le décompilateur remplace alors la lecture par la valeur de l'image (0 : un vidage de RAM, pas une
  valeur initiale). Les bornes sont vraies, la table donne le cas 0, les autres cas sont « unreachable ».
  Le C garde `if (lobby_toys_model != 0) { cas 0 }`. Un override de table sur un indice constant fait
  mourir Ghidra 12.1.2.
- Même repli dans la même fonction : `NStack_40.r = 0.0` (couleur rouge lue dans `DAT_8c527ee3`,
  constante elle aussi).

### Essais (copie du projet de la passe 1, lecture seule, `gs/Lobby.java` du brouillon)

| Essai | Tables rendues | `switch` | Remarque |
|---|---:|---|---|
| tel quel | 0 | non | « Exceeded maximum restarts », 55 blocs « unreachable » |
| overrides d'appel retirés | 0 | non | même texte |
| convention `__stdcall` au lieu de `__mw_fpscr` | 0 | non | même texte |
| sans élimination des blocs inaccessibles | 0 | non | `if ((true) && model && (true) && (true))` : bornes repliées |
| override de table | — | — | « Decompiler process died » |
| **`DAT_8c527f10` en mutabilité normale** | **1** (7 cas) | **oui** | cas 0, 1, 2, 3, 6 comme la preuve ; « Exceeded » reste |

FPSCR : contexte `FPSCR_PR` = `FPSCR_SZ` = 0 sur tout le corps ; pas en cause. Le message « Exceeded
maximum restarts » reste après la correction ; il apparaît aussi dans d'autres fonctions à `switch`
(TBoss1Dragon 8C06C5D8, 8C06E1EC) et n'empêche pas le `switch`.

### Étendue et décision

Données marquées constantes dans des blocs inscriptibles (passe 1) :

| Bloc | Données définies | `CONSTANT` | dont `undefinedN` |
|---|---:|---:|---:|
| `data_bss` | 4 789 | 52 | 50 |
| `sdk_text_var*` | 188 | 5 | 5 |
| `system` | 177 | 48 | 43 |
| `game_data` (rodata et data mêlées) | 15 530 | 801 | 700 |

Les données de `data_bss`, `sdk_text_var*` et `system` sont lues par 47 fonctions ; celles de
`game_data` portent aussi de vraies constantes (chaînes, tables). Remettre la mutabilité normale changerait
le C de ces fonctions (des constantes deviendraient des lectures `DAT_`) : ce n'est pas « sans effet
ailleurs ». Non corrigé ; décision laissée à l'agent principal. Correction proposée : un post-script juste
après `DreamcastRE.java` qui remet en mutabilité normale les données `CONSTANT` des blocs `data_bss`,
`sdk_text_var*` et `system` (valeurs de vidage, jamais constantes), puis une passe pour mesurer le C.
Sans cette correction, `ApplyJumpTables` continue de retirer l'override de 8C241816 (aucune mort à
l'export).

Les deux fonctions TBoss1Dragon dont l'override fait mourir le décompilateur (8C06C5D8, 8C06E1EC)
lisent aussi une donnée constante (`DAT_8c479410`) ; la remettre en mutabilité normale ne change rien :
l'override y meurt toujours. La mort sur override d'une table retrouvée seule reste inexpliquée
(docs/217 §6).

## 4. US4 : `tools/check_bodies.py`

- **Étendues** : lignes `MATCH` de `tools/run_proofs.sh -v` (adresse, taille de l'objet recompilé :
  code, pools, tables, rembourrage). `tools/rebuild.sh` lance maintenant `run_proofs.sh -v` vers
  `build/logs/00-proofs.log` ; en cas d'échec, il affiche le journal sans les lignes `MATCH`. Les
  lecteurs de ce journal (`coverage.py`, `match_units.py`, `translation_units.py`) ne lisent que les
  lignes de fichier, non indentées : inchangés. Sans tailles dans le journal (preuves sautées, pas de
  mwshc), l'outil ne vérifie rien et sort 0 (reconstruction identique sans `tools/external`).
- **Code atteint** depuis l'entrée, dans l'étendue : flot linéaire, `bt`/`bf` des deux côtés, délai de
  `bt.s`/`bf.s`, cibles de `bra`, retour des appels (`bsr`, `bsrf`, `jsr`), cas de
  `symbols/jump-tables.csv`, sauts longs à cible constante dans l'étendue (`mov.l lit,rN ; jmp @rN` ou
  `mov.w/mov.l lit,rN ; braf rN`). Tous les délais comptent. Un saut hors de l'étendue est un appel
  terminal.
- **Constats** : `tronque` (code atteint > corps de `functions.csv`, en octets) ; `debut` (début de
  `functions.csv` dans l'étendue, non prouvé) ; `absente` (fonction prouvée absente de
  `functions.csv`).
- **Restes admis** : `symbols/body-exceptions.csv` (`function,kind,value,provenance,confidence,note`).
  `--check` échoue sur un constat non listé, sur une valeur différente, et sur une ligne qui ne
  correspond plus à rien (la liste reste exacte). Une ligne : `8C18EA40,tronque,2` (`__throw`, `jmp @r0`
  suivi d'un mot nul en délai).
- **Branchement** : `tools/rebuild.sh`, juste après `check_proofs_symbols --check` (journal
  `build/logs/06-check-bodies.log`, dernière ligne affichée). 0,5 s, sans Ghidra, sortie triée.
- **Limite** : `functions.csv` donne la taille du corps, pas ses plages. Un corps qui garde des octets
  hors du code atteint et en perd autant ailleurs passerait. Un corps plus grand que le code atteint est
  compté sans être signalé (0 cas).

| Mesure (14 944 fonctions prouvées, journal de la passe 1) | Avant | Après |
|---|---:|---:|
| Corps plus courts que le code atteint | 2 (104 octets) | 1 (2 octets, admis) |
| Débuts non prouvés dans une étendue prouvée | 1 (8C04A718) | 0 |
| Fonctions prouvées à `switch` suivi / à saut long interne | 451 / 8 | 451 / 8 |

Écart avec docs/217 §5 (3 corps, 106 octets) : `__ptmf_scall` 8C18EC4C n'est plus compté. Son mot nul
de délai (8C18EC62) est hors de l'étendue prouvée (22 octets) ; l'outil de brouillon de la phase 113
le comptait quand même.

## 5. Passes

Ghidra 12.1.2, `tools/rebuild.sh` du worktree sous `systemd-inhibit --what=sleep:idle`, une passe à la
fois.

| Passe | Résultat | md5 de `symbols/` (hors `coverage-history.csv`) |
|---|---|---|
| 1 | EXIT 0 ; 20 030 décompilées, 0 échec ; `check_types` OK ; `gen_sources --check` OK ; 0 contradiction ; preuves 1 380 fichiers, 0 échec ; `check_bodies --check` OK | `54e0f068408245252e8ebcdefd9df930` |
| 2 | mêmes critères, EXIT 0 | `a006fade696404a2379371a6d8c2dc16` |
| 3 | mêmes critères, EXIT 0 | `a006fade696404a2379371a6d8c2dc16` (point fixe) |

La passe 2 diffère de la passe 1 par `analysis-signatures.csv` et `signatures.csv` (12 signatures) :
`infer_signatures.py` lit le `functions.csv` de la passe précédente, et le corps de 8C048F80 contient
maintenant la fin commune (types d'arguments de `damage_to_level_ratio`, `battle_record_attack_damage`,
des `*_receive_player_attack` virtuels ; notes « avant: » des signatures prouvées). Une passe de retard,
comme `function-names.csv`. Entre les passes 2 et 3, `build/decomp` ne change que d'une ligne dans
8C06 (TBoss1Dragon, `DAT_8c29018c` : oscillation connue de l'export). `README.md` est réécrit par la
passe (tableau d'avancement).

Chiffres (passe 3 ; avant = fin de phase 113) :

| Mesure | Avant | Après |
|---|---:|---:|
| Fonctions | 20 031 | 20 030 |
| Octets de code (`functions.csv`) | 2 602 180 | 2 602 632 |
| `matched` / `matched_bytes_pct` | 13 864 / 98,29 | 13 864 / 98,30 |
| `shc_matched` / `shc_matched_bytes_pct` | 1 041/1 174 / 73,91 | 1 041/1 174 / 73,91 |
| Corps tronqués (code atteint, §4) | 2 (104 octets) | 1 (2 octets, admis) |
| « Could not recover jumptable » | 142 | 142 |
| « Treating indirect jump as call » | 143 | 142 |
| « Switch is manually overridden » | 3 | 4 |
| « Conditional execution: Illegal op in iblock » | 1 | 0 |

Les deux avertissements disparus étaient dans 8C048F80 : le `jmp @r2` vers la fausse fonction y était
lu comme un appel. `matched_bytes_pct` monte de 0,01 : le corps de 8C048F80 (prouvé) gagne les 102 octets de la
fausse fonction (non prouvée), et le total gagne 452 octets du SDK hors jeu. `build/decomp` change dans
12 fichiers : 8C04 (8C048F80), 8C3C et 8C3F (SDK), 8C06 (oscillation), et 8 fichiers où seuls les
commentaires de signature changent (passe 2).

## 6. Points à vérifier

- **Mutabilité `CONSTANT` de `DreamcastRE`** (§3, P1.25) : décision de l'agent principal. Elle fausse le
  C d'environ 47 fonctions qui lisent `data_bss`, `sdk_text_var*` ou `system` (au moins
  `TLobbyBall_render`). Les 801 données de `game_data` demandent un tri.
- **Règle `tail`** : nouvelle exception au caractère collant de `function-bounds.csv` (une ligne). À
  relire.
- **`run_proofs.sh -v`** dans `rebuild.sh` : le journal `00-proofs.log` passe de ~1 400 à ~18 000 lignes.
- **Override de 8C048F80** : le décompilateur ne retrouvait la table seul que quand le corps s'arrêtait
  avant la fin commune ; l'override est posé par `ApplyJumpTables` (choix par décompilation, déterministe).
- **`__throw`** : 2 octets admis dans `body-exceptions.csv`.
- **`coverage-history.csv`** : réécrit par les passes, restauré à chaque fois, non versé.

## 7. Écarts aux consignes

- Copie du projet Ghidra de la passe 1 dans le brouillon (`scratch-1/gh`) pour les essais de §3, en
  lecture seule (`-readOnly`) ; jamais `build/ghidra` directement. La mission n'indiquait pas de copie.
- Aucun autre écart. `proofs.csv` et `tests/` inchangés. Rien de copié du SDK ni de l'autre
  décompilation.

## 8. Auto-contrôle

10 lignes SDK de `symbols/jump-tables.csv` tirées au hasard (graine 2026) : 8C3990B0, 8C3EABCE, 8C3EEB64,
8C3F995A, 8C3F441A, 8C3FCC42, 8C3C8F3C, 8C3F3CC2, 8C3ED214, 8C3ED858. Pour chacune, relu dans
`sh-elf-objdump` : la borne (`mov #N,r1 ; cmp/hs r1,r0 ; bt/bf défaut`, avec `add #-1` pour 8C3F441A
et `add #-16` pour 8C3F3CC2) égale à `entries`, la séquence `shll ; mova ; mov.w @(r0,r1),r0 ;
braf r0 ; nop`, et les cibles calculées à la main depuis les demi-mots de la table (braf + 4 +
décalage) pour les trois premières et la dernière. **10/10 conformes.**
