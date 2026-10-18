# 64 — Unités recompilées, septième série (phase 14, chantier US3)

_2026-10-18. Chantier US3 de `specs/013-fpscr-islands-units/` (SC-003)._

Ce chantier prolonge [57](57-units-6.md). Il ajoute des **unités de traduction complètes** (toutes
les fonctions du jeu d'une unité de `symbols/translation-units.csv` recompilées à l'octet) et des
**familles** de fonctions de même forme. Les trois compilateurs hors dépôt de
[50](50-toolchain-search.md) restent choisis par fichier : `mwshc` du 21 mars (défaut), `mwshc` du
12 mai (`// @compiler r3`), plug-in IDE R3 du 2 juin (`// @compiler r3ide`). Les patterns sont
rangés dans [45](45-codegen-patterns.md).

## Bilan

```text
$ tools/run_proofs.sh | tail -3                      # les trois compilateurs presents ; code 0
files: 469  as expected: 469  failed: 0  errors: 0
byte-identical functions: recompiled 4358, runtime library 44; counter-proofs failing as expected: 28
relocations of the passing proofs: 11869 of 12215 checked against the image (@sym), the rest masked
$ MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x tools/run_proofs.sh | tail -3   # sans les builds R3 : code 0
files: 469  as expected: 386  failed: 0  errors: 0  skipped (no mwshc R3 / R3 IDE plug-in): 83
$ python3 tools/match_units.py --check | head -1     # code 0, aucune declaration en echec
units: 1014  complete: 411  partial: 507  untouched: 96
$ python3 tools/coverage.py --no-append | tail -3
matched          4358
matched_bytes_pct 11.31
units_complete   411
```

| | Avant (HEAD de la phase 14) | Après | SC-003 |
|---|---:|---:|---|
| Unités complètes (même `translation-units.csv`) | 356 | **411** (+55) | ≥ 30 nouvelles : atteint |
| … dont unités de code (hors lignes `__sinit`) | | **+38** | ≥ 30 même sans les `__sinit` |
| Part des octets du jeu recompilés | 10,07 % | **11,31 %** (+1,24 point) | ≥ 11 % : atteint |
| Fonctions du jeu nouvellement recompilées | — | **423** (22 174 octets) | |
| Fonctions recompilées (suite) | 3 935 | 4 358 | |
| Fichiers de la suite | 434 | 469 (+35, dont 2 contre-épreuves) | |
| Lignes de `symbols/proofs.csv` | 4 336 | 4 765 (+429) | |

Les « 55 unités » sont celles que la comparaison « étiquettes des fichiers suivis par git contre
étiquettes actuelles » rend complètes sur le même CSV (script de contrôle non versionné). 17 sont des
lignes `__sinit` du CSV (une ligne par initialiseur statique, `sinit_text`) ; les 38 autres sont des
unités de code. Le total des unités du CSV passe de 1 015 à 1 014 sans changement du CSV : une unité a
perdu sa dernière fonction « du jeu » par le travail d'un autre chantier (`sdk-matches.csv` ou
bornes) ; ce n'est pas une suppression de ce chantier.

**Essai de régénération** (fait puis annulé : `symbols/translation-units.csv` n'est pas un fichier de
ce chantier) : `python3 tools/translation_units.py` sur cet état donne 411 unités complètes et
`match_units.py --check` à 0. Avec `TItemWpnScythe` passé en `// @unit`, le CSV régénéré coupe
l'unité (8C17B444-8C17B6E4, `cut=proof`) : 412 unités, `--check` à 0. Voir « Points pour l'agent
principal ».

## 1. Méthode

1. **Grappes de même forme** : toutes les fonctions du jeu non prouvées sont groupées par forme
   (instructions égales, immédiats 8 bits et literal pool exceptés, `match_siblings.shape`), puis
   triées par octets et par unités qu'elles achèvent (script de travail `clusters.py`). Un
   représentant est écrit à la main (`families_p14_reps.cpp`, ou `families_p14_reps_r3ide.cpp`),
   puis une famille `phase=14` est ajoutée à `tools/match_siblings.py`.
2. **Unités presque complètes** : unités à une ou deux fonctions manquantes après les familles
   (`near.py`, script de travail), écrites dans `tests/mwshc/units/`.
3. **Initialiseurs statiques** : chaque `__sinit` non prouvé, écrit dans `tests/mwshc/sinit_*.cpp`
   (un fichier par initialiseur : mwshc nomme `___sinit_<fichier>`).
4. **Choix du build** : chaque échec est rejoué avec les trois builds (`try3.sh`, script de travail :
   la même source avec `@compiler mars`, `r3`, `r3ide`) avant toute réécriture.
5. **Membres apparus** : les familles des phases 12 et 13 sont rejouées dans un fichier nouveau
   (`families_p14b.cpp`) ; les anciens fichiers ne sont pas régénérés. Deux représentants des
   familles de `match_candidates.py` (renommés depuis) sont retrouvés par leur adresse
   (`REP_FALLBACK`).

## 2. Unités nouvelles

Compilateur : `mars` = défaut ; `r3ide` = plug-in du 2 juin ; `3` = les trois builds conviennent.

| Unité | Fonctions (ajoutées) | Compilateur | Ce qui manquait / recette |
|---|---|---|---|
| 25 PNJ `TObjNpc*` (MaleTall, Female{Base,Child,Dwarf,Fat,Macho}, Soldier{Base,Macho}, GovernorBase, NurseBase, SecretaryBase, NHW/HRM/NFW/NFM/HFW 00 et 01, HHM00, ARW00, ARM00, AHM01) | 4 ou 5 (1 ou 2) ; FemaleMacho 12 (3) | mars | libération du modèle (`npcrel22` : `if (g) TBinModel_release(g, 1);`, sans remise à zéro, [35](35-globals-2.md) §2.1) ; chargement et libération REL + PVM (`npcload32`, `npcfree42`) |
| `TOFenceAncientBase` | 9 (5, fichier nouveau) | mars | constructeur (parent relayé sans code, P2.12), rendu (allumée : angles Z, X, Y et échelle de l'objet Ninja), `run_task`, mises à jour allumée et éteinte (distance des joueurs ou drapeau d'interrupteur), `include/fence.h` |
| `TOFenceAncient01` à `04` | 9 chacune (5) | mars | constructeur (this sur la pile, P3.5 ; couleur bornée ; `unsigned` → float, P6.9), chargement (4 textures), libération (boucle ; 04 : déroulée), allumage et extinction (03 et 04 : boucle sur 4 parties). 02 à 04 dérivées de 01 par substitution |
| `TOMonumentAncient01` | 7 (2) | r3ide | `create` à constructeur inline suivi d'appels (§9 cas 2) ; rendu (résultat du test de visibilité rangé en +0x118) |
| `TObjNpcRico` | 8 (1) | 3 | rendu (lumières de l'entité et de la zone, objet fixe ou mouvement) |
| `unit_8C217F10`, `unit_8C1DCB78` | 2 (1) | mars | relais (`tail6`, `families_p14b.cpp`) et bits du mot 8C480924 ; fermeture de la fenêtre +0x58 de `window_ctrl` |
| `unit_8C14E3B4` | 2 (1) | mars | table d'UV (`strip_uv_table_build`) ; la libération est un membre de `relz24` |
| `unit_8C1C2FD8` | 2 (1) | mars | assertion inline d'en-tête (P5.9) puis chargement BML |
| `TSeqVarsEdit_8C03D52C`, `TSetEvtScriptTest_8C03D55C` | 1 | mars | `new C(tl_N)`, taille dans le pool (`newtl34`) |

**Initialiseurs statiques** (17 lignes `__sinit` du CSV, docs/45 P4.18) : `str_csnVector`
(constructeur inline {0, tampon}), `TLobby` (deux `__construct_array` sans destructeur),
`TObjPlayer_8C01E5C0` (deux tableaux et `battle_rules`), `TProtocol`, `TObject_8C0330E4`
(`main_task` et deux `TObject(0)`), `TObjEneBm5Wolf` (deux listes à destructeur hors ligne),
`TBoss1Dragon` (cinq produits par une échelle), `TAdDialing` (`TObject(0)` global),
`TBoss2DeRolLe_8C14342C` (tableau partiellement dynamique), `TObjBoss2CeilJunk`, `TAdVmuSaveCheck`
et `TQuestVmDownLoadServer` (`PSOV2Encryption` global, appel terminal), `TWindowDD`,
`TWindowDD_WS_String`, `TWindowDD_WS_Word` (flottants et mots d'une autre unité), `TChallenge`
(copie d'une structure de 1 300 octets), `TObjCHTimeWin` (32 résultats de recherche). Tous mars.

## 3. Familles générées

`tests/mwshc/families_p14_reps.cpp` (38 fonctions écrites à la main, mars, dont 36 représentants
et deux membres de familles de `match_candidates.py`) ; `families_p14_reps_r3ide.cpp` (6, plug-in) ;
`python3 tools/match_siblings.py tests/mwshc/families_p14.cpp` (293 fonctions, mars, 38 familles) ;
`… families_p14_r3ide.cpp` (17 fonctions, 6 familles, plug-in) ; `… families_p14b.cpp --kinds
<familles des phases 12 et 13>` (20 membres apparus : `tail6` 6, `clr8` 8, `two20` 1, `three26` 4,
`newtl32` 1).

| Famille | N (+ représentant) | Représentant | Forme |
|---|---:|---|---|
| `empty4b` | 74 | 8C0104FC (prouvé en phase 9) | fonction vide, membres apparus depuis la famille `empty4` |
| `npcrel22` | 43 + 1 | 8C11F8DC | libération du modèle d'un PNJ (sans remise à zéro) |
| `memchk32` | 17 + 1 | 8C0756A4 | assertion : 0x1000 mots nuls depuis 8C004000 (P5.9) |
| `relz24` | 15 + 1 | 8C0F8024 | libération d'une globale (drapeau 1), puis globale = 0 |
| `npcload32`, `npcfree42` | 13 + 1 chacune | 8C1A43B0, 8C1A43E4 | ressources d'un PNJ : REL et PVM |
| `relnz28` | 8 + 1 | 8C013FA4 | libération d'une globale non nulle, puis 0 |
| `deadspot68` | 7 + 1 | 8C10840C | `TDeadSpot_create` : rayon flottant chargé par `mova` (`{M0}`) |
| `cont82`, `key70` | 6 + 1 chacune | 8C08460C, 8C1E3720 | destructeur de conteneur ; touche de fonction du clavier |
| `vs2dtor94`, `rock78`, `reltex56`, `relmt48`, `run4_36`, `newtl34`, `confirm90` | 5 + 1 chacune | 8C2575C4, 8C1CF0D4, 8C10BB48, 8C080DD4, 8C0ECEC4, 8C03D55C, 8C1D24D4 | épave VS2 ; rocher (P4.24) ; texture [0], modèle, `delete[]` ; modèle puis texture ; quatre appels ; `new C(tl_N)` ; menu de confirmation (P5.11) |
| `field66`, `qcol66`, `plsend60`, `scroll84`+`scroll84b` | 4 + 1 chacune | 8C04FC60, 8C19E5A8, 8C02688C, 8C157700 | champ confié à une fonction ; collision de quête ; sous-commande du joueur ; bornes de défilement |
| `child72`, `member74`, `win72`, `contanc90`, `dd262`, `doorload162`, `objstate110`, `prow94`, `msg66`, `pend58`, `killdt66`, `techit166`, `yesno56` | 3 + 1 chacune | 8C07C1D4, 8C0836CC, 8C199470, 8C1E48B8, 8C2146E0, 8C13297C, 8C0543C8, 8C0A9104, 8C1F1D14, 8C10688C, 8C0C6B24, 8C0AD554, 8C1D4278 | fils détruit ; membre détruit avec −1 ; deux `delete` ; conteneur antique (P4.24) ; état de liste de `TWindowDD` ; porte à deux modèles ; état d'objet 6x0B ; ligne d'éditeur ; fenêtre de message ; attente de message de boutique ; fils détruit sans oubli ; impacts multiples (P5.5) ; oui/non (P5.11) |
| `warp94`, `expl94`, `tec106`, `season102`, `key90`, `phdtor70`, `warprender264`, `photon254`, `phdtor82` | 2 + 1 chacune | 8C089828, 8C1C0CEC, 8C0B1284, 8C1D8AF8, 8C1E35DC, 8C155E84, 8C08996C, 8C1567EC, 8C14E740 | portail (P4.24) ; machine explosive ; technique à projectiles ; objet saisonnier ; F1 à F3 ; photon ; rendu de portail ; rendu de photon ; photon avec retrait |

Nouveautés de `tools/match_siblings.py` : champs `{MN}` (mot adressé par un `mova`, en littéral
flottant exact : demande de [57](57-units-6.md) pour `TDeadSpot_create`), `{XN}` (mot du pool lu
comme flottant), `{nN}` (opposé d'un immédiat) ; `h16(adresse)` dans `check` ; clé `pragma` ; clé
`compiler` par famille et choix du fichier `families_p14_r3ide*` ; conflit de déclaration détecté
aussi par le nom d'une globale (`extern T g_X;` de deux types). `tools/match_candidates.py` :
`REP_FALLBACK` (quatre représentants renommés, retrouvés par adresse). Point fixe vérifié :
`families_p12.cpp`, `families_p13.cpp` et `families_p13b.cpp` se régénèrent à l'identique (les
membres apparus sont étiquetés par `families_p14b.cpp`, donc laissés de côté) ; `families_p14*.cpp`
aussi.

## 4. Choix du compilateur

Trois fichiers portent `// @compiler r3ide` : `families_p14_reps_r3ide.cpp`, `families_p14_r3ide.cpp`
et `units/TOMonumentAncient01.cpp`. Raisons : `x |= k` sur un `unsigned short` (P5.11, mars omet
l'`extu.w` ; r3 convient aussi), lecture directe de deux u16 (P5.5, r3 aussi), ordre des
chargements (rendu de portail et de photon, destructeur de `TPhotonGolla` : `this` en dernier, §9
cas 1 ; r3ide seul), constructeur inline suivi d'appels (§9 cas 2). Tout le reste est au build de
mars ; les trois builds conviennent à `TObjNpcRico`. Aucune fonction ne demande mars seul.

## 5. Impasses et non tentés

- **`TORockCave*_create`** (9 × 184/186 octets, 3 × ~200, unité heuristique `TORockCaveBrakable`) :
  constructeurs inline sur trois niveaux ; avec `inline_depth(2)` et le plug-in, seul écart :
  l'image garde l'adresse de `rock_cave_model` en r13 et relit `this` sur la pile, mwshc range
  `this` en r13. Essais : trois builds, `-O2`/`-O3`, locale `BinModel *`, ordre texlist/modèle,
  parent en paramètre (docs/45 §9).
- **`__sinit` de `unit_8C10BEB8`** (8C28DB28, inventaire) : seul écart : ordre de deux mots du pool
  (0x3C0 puis `&objet` dans l'image). Essais : trois builds, `-O2`/`-O3`, `noauto`, membres
  initialisés par appel explicite, objet `static`.
- **`icon_line_item_set_no_item`/`_trap`/`_mail`** (3 × 140 octets, unité heuristique
  `TItemMagEditor`) : l'image teste l'adresse du littéral puis la recharge pour `strncpy` ; mwshc
  replie le test (littéral direct ou dans une fonction inline) ou garde l'adresse en r10 (variable
  locale, tableau `extern`). Essais : trois builds, `-O2` à `-O4,p/s`.
- **Non tentés faute de temps** : `TOKey*` (ctor 232 × 3, `run_task` 148 × 4 : base `TOKey` à
  décrire), `TOMineIcon01..04` (ctors de 418 octets, copies de vecteurs P8.15), techniques à
  projectile `TTecFoie`/`TTecGiBarta`/`TTecMegid`/`TTecGiFoie` (seuls destructeurs et `on_hit_target`
  faits), armes de [57](57-units-6.md) §5, portes `TODoor*`
  (create 214 × 3, render 158 × 3), `qop_8C`/`8D`/`8E` (162 × 3), `TLobby_*_list_handle_input`
  (136 × 3), `cmd_07`/`08`/`1F` (132 × 3), `TBoss4Type3` (`__sinit` de 1 056 octets, pool au
  milieu), `__sinit` de `TObjWarpLobby` (270) et `TWindowDD_WS_ScrollBar` (230).
- **Essais sans succès (puis résolus)** : `TOFenceAncientBase::render` avec `NjObject *o` déclaré
  avant le `push` (la lecture doit précéder `njPushMatrixEx`) ; la classe de base avec cinq slots de
  trop (décalage +8) ; `TWindowDD::handle_list_8` avec `?:` (exts.w) et la branche `== 7` d'abord ;
  `object_send_update_state` avec `k <= 0xB9F` (P5.8) et l'objet relu ; le menu de confirmation en
  mars (P5.11) ; `TTecBarta::on_hit_target` avec l'ordre `kind` puis `power` et deux slots de trop ;
  `TPhotonGolla` en mars (§9 cas 1).

## 6. Contradictions preuve ↔ symboles (pour l'US4/US5)

| Adresse | Symbole | Fichier | Ce que dit la preuve |
|---|---|---|---|
| 8C03D3C4 | `switch_flag_is_set_current_floor` | signatures | l'appelant de `TOFenceAncientBase` passe un `long` sans extension et lit le résultat en octet (`extu.b`) ; `units/TSwitch.cpp` le déclare `long (unsigned short)` |
| 8C11F8DC et 42 voisines | `FUN_8c11f8dc`… | functions.csv | libération du modèle global du PNJ voisin (`TObjNpc*_model`) : `if (g) TBinModel_release(g, 1)` |
| 8C0756A4 et 16 voisines | `FUN_8c0756a4`… | functions.csv | copie hors ligne de l'assertion « 0x1000 mots nuls depuis 8C004000 » |
| 8C10BB48, 8C080DD4 | `FUN_8c10bb48`, `TObjLazerFence_…` | functions.csv | libération des ressources de `TOBarrierEnergy01` (globales 8C4E87C0/C4) ; 8C080DD4 libère `TObjLazerFence_model` puis `_texlist` |
| 8C01BB78, 8C02CC68 | `FUN_8c01bb78`, `FUN_8c02cc68` | functions.csv | constructeurs (hors ligne, 8C01BB78 vide) des éléments de `game_lobby_players` et du tableau 8C42D83C (20 octets) |
| 8C28E284 | `PSOV2Encryption_ctor_wrap` | functions.csv | c'est le `__sinit` de l'unité `TAdVmuSaveCheck` (objet global 8C4EC4F8) |
| 8C0F2674 | `TOFenceAncientBase_ctor` | signatures | `(this, parent)` : le parent est relayé sans code (P2.12) |
| 8C2146E0 | `TWindowDD_handle_list_8` | class-fields | +0x8C est un entier (comparé par `cmp/eq`), pas un flottant ; +0x24 tableau de deux fenêtres de mots |
| 8C0A8D08 | `debug_menu_print_float_value` | signatures | méthode : `(this, valeur *, libellé, ligne, drapeaux)` |
| 8C14E3B4 | `FUN_8c14e3b4` | functions.csv | création de la table d'UV de `pm_mdl_model` (malloc9 de 20, `strip_uv_table_build`), rangée en 8C4EB140 |
| 8C217F1C, 8C1DCB84 | `FUN_…` | functions.csv | effacent les bits 4 et 2 du mot 8C480924 ; 8C1DCB84 ferme la fenêtre +0x58 de `window_ctrl` |

## 7. Patterns versés dans docs/45

- **P4.24** (nouveau, prouvé, contre-épreuve `xfail_p14_inline_dtor_depth.cpp`) : destructeurs
  parents définis dans la classe sur deux niveaux : `#pragma inline_depth(2)`.
- **P5.11** (nouveau, prouvé, contre-épreuve `xfail_p14_u16_or_mars.cpp`) : `x |= k` sur un champ
  `unsigned short` : `extu.w` après `mov.w` avec les builds R3, absent avec mars.
- Compléments : **P2.4** (variable `short` contre `?:`), **P2.13** (ordre des champs d'une
  structure par valeur), **P3.1** (valeur 0/1 gardée après une jointure, `-O4`), **P4.18** (17
  `__sinit` de formes nouvelles), **P5.5** (lecture directe : prouvé avec R3), **P5.9** (copies hors
  ligne de l'assertion inline) ; index rapide (2 lignes) ; §9 « Autres écarts » (3 lignes) ; §10
  « Familles générées » (phase 14) ; Bilan recompté (109 → 115, en comptant P1.11, P3.11, P6.10 et
  P7.15 des chantiers de la phase 13).

## 8. Auto-contrôle (20 tirages, graine 2026)

Tirage `random.seed(2026); random.sample(…, 20)` parmi les 429 lignes ajoutées à
`symbols/proofs.csv`, puis relecture : correspondance et relocations dans la sortie de
`mw_compare.py`, désassemblage relu pour la forme et le nom.

| Adresse | Nom (functions.csv) | Fichier | Contrôle |
|---|---|---|---|
| 8C0EA144 | `FUN_8c0ea144` | families_p14 (`memchk32`) | MATCH ; assertion 0x1000 mots |
| 8C14EF4C | `FUN_8c14ef4c` | families_p14 (`empty4b`) | MATCH ; `rts ; nop` |
| 8C1BF0A8 | `FUN_8c1bf0a8` | families_p14 (`relz24`) | MATCH, 2/2 ; libération puis 0 |
| 8C1C0E60 | `TOExplosiveMachine02_dtor` | families_p14 (`expl94`) | MATCH, 5/5 ; vtable 8C280D40 = TOExplosiveMachine02 |
| 8C1F1D14 | `overwrite_save_notice_create_message` | families_p14_reps | MATCH, 5/5 ; texte du groupe 19 |
| 8C0B6FDC | `TTecPlayerInfluence_dtor` | families_p14 (`field66`) | MATCH, 5/5 ; vtable 8C271638, champ +0xF8 |
| 8C10BB48 | `FUN_8c10bb48` | families_p14_reps | MATCH, 6/6 ; ressources de `TOBarrierEnergy01` |
| 8C1DCB6C | `thunk_FUN_8c1dcb84` | families_p14b (`tail6`) | MATCH, 1/1 ; `jmp` vers 8C1DCB84 |
| 8C1E3A78 | `TWindowKeyBoardBase_key_f10` | families_p14 (`key70`) | MATCH, 1/1 ; raccourci 17 = F10 |
| 8C1CD2E0 | `TWindowMenuIconLine_dtor` | families_p14 (`win72`) | MATCH, 6/6 ; vtable 8C281D98 |
| 8C1A23EC | `FUN_8c1a23ec` | families_p14 (`npcrel22`) | MATCH, 2/2 ; `TObjNpcNurseBase_model` (8C4ED140) |
| 8C269774 | `FUN_8c269774` | families_p14 (`empty4b`) | MATCH |
| 8C1D24D4 | `TWindowSubSymbolChat_create_sound_confirm` | families_p14_reps_r3ide | MATCH, 5/5 ; bits 0x40 et 0x80 |
| 8C1C71AC | `FUN_8c1c71ac` | families_p14 (`npcrel22`) | MATCH, 2/2 |
| 8C257520 | `FUN_8c257520` | families_p14 (`npcrel22`) | MATCH, 2/2 |
| 8C2668C4 | `FUN_8c2668c4` | families_p14 (`memchk32`) | MATCH |
| 8C265FBC | `FUN_8c265fbc` | families_p14 (`memchk32`) | MATCH |
| 8C1B72D8 | `TBoss4DarkFalz_host_die_type2_stub` | families_p14 (`empty4b`) | MATCH ; talon vide, nom concordant |
| 8C260EE4 | `FUN_8c260ee4` | families_p14 (`memchk32`) | MATCH |
| 8C2664FC | `FUN_8c2664fc` | families_p14 (`empty4b`) | MATCH |

**20/20 conformes** ; les noms relus concordent avec le code (les `FUN_` sont décrits au §6).

## 9. Points pour l'agent principal

- **`TItemWpnScythe`** : rester en `@unit-partial` tant que `translation-units.csv` n'est pas
  régénéré. Avec `// @unit TItemWpnScythe` puis `python3 tools/translation_units.py` (fait par
  `tools/rebuild.sh`), l'unité est coupée et complète (essai : 412 unités, `--check` à 0). Faire les
  deux dans le même passage.
- `symbols/translation-units.csv` n'est pas modifié par ce chantier (essai annulé). La reconstruction
  donne 411 unités complètes avec les sources de ce chantier.
- `families_p14b.cpp` doit rester : sans lui, `families_p12.cpp` et `families_p13.cpp` régénérés
  reprendraient les 20 membres apparus (même résultat, autre fichier).
- Aucun téléchargement fait ni demandé.

## 10. Fichiers touchés

- `tests/mwshc/` (nouveaux) : `families_p14.cpp`, `families_p14_r3ide.cpp`, `families_p14b.cpp`,
  `families_p14_reps.cpp`, `families_p14_reps_r3ide.cpp`, 17 `sinit_*.cpp`,
  `units/TOFenceAncientBase.cpp`, `units/TOFenceAncient01..04.cpp`, `units/TOMonumentAncient01.cpp`,
  `units/TObjNpcRico.cpp`, `units/unit_8C14E3B4.cpp`, `units/unit_8C1C2FD8.cpp`,
  `units/unit_8C1DCB78.cpp`, `units/unit_8C217F10.cpp`, `include/fence.h`,
  `xfail_p14_inline_dtor_depth.cpp`, `xfail_p14_u16_or_mars.cpp`.
- `tools/match_siblings.py` : 44 familles `phase=14`, champs `{MN}`, `{XN}`, `{nN}`, `h16`, clés
  `pragma` et `compiler`, conflit par nom de globale, choix des familles par nom de fichier.
- `tools/match_candidates.py` : `REP_FALLBACK` (représentants renommés).
- `symbols/proofs.csv` (+429 lignes : 423 fonctions, 6 vtables), `docs/45-codegen-patterns.md`, ce
  document.
