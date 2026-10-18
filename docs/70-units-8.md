# 70 — Unités recompilées, huitième série (phase 15, chantier US4)

_2026-10-19. Chantier US4 de `specs/014-islands-fields-feedback/` (SC-004)._

Ce chantier prolonge [64](64-units-7.md). Il ajoute des **unités de traduction complètes** (toutes
les fonctions du jeu d'une unité de `symbols/translation-units.csv` recompilées à l'octet) et des
fonctions isolées. Les trois compilateurs hors dépôt de [50](50-toolchain-search.md) restent
choisis par fichier : `mwshc` du 21 mars (défaut, « mars »), `mwshc` du 12 mai (`// @compiler r3`),
plug-in IDE R3 du 2 juin (`// @compiler r3ide`). Les patterns sont rangés dans
[45](45-codegen-patterns.md).

## Bilan

```text
$ tools/run_proofs.sh | tail -3                      # les trois compilateurs presents ; code 0
files: 499  as expected: 499  failed: 0  errors: 0
byte-identical functions: recompiled 4491, runtime library 44; counter-proofs failing as expected: 28
relocations of the passing proofs: 12429 of 12771 checked against the image (@sym), the rest masked
$ MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x tools/run_proofs.sh | tail -3   # sans les builds R3 : code 0
files: 499  as expected: 390  failed: 0  errors: 0  skipped (no mwshc R3 / R3 IDE plug-in): 109
$ python3 tools/match_units.py --check | head -1     # code 0, aucune declaration en echec
units: 1016  complete: 453  partial: 483  untouched: 80
$ python3 tools/coverage.py --no-append | tail -3
matched          4491
matched_bytes_pct 12.04
units_complete   453
```

| | Avant (HEAD de la phase 15) | Après | SC-004 |
|---|---:|---:|---|
| Unités complètes (même `translation-units.csv`) | 411 | **453** (+42) | ≥ 30 nouvelles : atteint |
| … dont lignes `__sinit` | | 0 | les 42 sont des unités de code |
| Part des octets du jeu recompilés | 11,31 % | **12,04 %** (+0,73 point) | ≥ 12 % : atteint |
| Fonctions du jeu nouvellement recompilées | — | **133** (13 008 octets) | |
| Fonctions recompilées (suite) | 4 358 | 4 491 | |
| Fichiers de la suite | 469 | 499 (+30) | |
| Lignes de `symbols/proofs.csv` | 4 765 | 4 914 (+149 : 133 fonctions, 16 vtables) | |

Les nombres « avant » sont ceux de la clôture de la phase 14 ([64](64-units-7.md)) ; la suite
compte aussi les fichiers ajoutés en parallèle par les autres chantiers de la phase 15 (499 en
tout). Les 42 unités sont celles qui contiennent une des 133 fonctions et sont devenues
complètes (contrôle par `tools/match_units.py`, script de travail non versionné).

**Essai de régénération** (fait puis annulé : `symbols/translation-units.csv` n'est pas un fichier
de ce chantier) : `python3 tools/translation_units.py` sur cet état donne **455** unités complètes
(1 018 unités) et `match_units.py --check` à 0. Avec en plus `TItemWpnScythe` passé en `// @unit`,
le CSV régénéré coupe l'unité (8C17B444-8C17B6E4, `cut=proof`) : **456** unités, `--check` à 0. Sans
régénération, `// @unit TItemWpnScythe` met `--check` à 1 (unité inconnue) : le fichier reste en
`@unit-partial` (voir « Points pour l'agent principal »).

## 1. Méthode

1. **Unités presque complètes** : unités à une, deux ou trois fonctions manquantes
   (`near.py`, script de travail), écrites d'abord par ordre de taille.
2. **Blocages anciens rejoués** : chaque fichier `@unit-partial` des phases 8 à 10 garde ses
   meilleures écritures sans `@addr` (« (non prouvé) »). Un script de travail (`retry.py`) les
   étiquette et les compile avec les trois builds. Le plug-in du 2 juin en lève neuf sans
   retouche (§3).
3. **Jumeaux** : fonctions non prouvées de même forme qu'une fonction prouvée (instructions égales,
   immédiats et pool exceptés, `match_siblings.shape`), script de travail `twins.py` (185 paires,
   5 278 octets au départ). La source du jumeau est copiée puis adaptée (armes, décors, menus).
4. **Armes et décors** : unités `TItemWpn*` laissées par [57](57-units-6.md) §5 (slots 49 à 57 sur
   le modèle des armes prouvées) et décors `TO*` dérivés de `TODecorBase` (constructeur en ligne
   dans `create`, rendu de hiérarchie à la main).
5. **Choix du build** : chaque échec est rejoué avec les trois builds (`try3.sh`, script de
   travail) avant toute réécriture.

## 2. Unités nouvelles

Compilateur : `mars` = défaut ; `r3ide` = plug-in du 2 juin ; `3` = les trois builds conviennent.

| Unité | Fonctions (ajoutées) | Compilateur | Ce qui manquait / recette |
|---|---|---|---|
| `areas_8C032AF0`, `areas_8C0C7B18`, `TObjEneLappy_8C05BFF0` | 1 (1) | mars | taille du tampon de la zone (table indexée), lumières Chunk (deux appels) |
| `areas_8C08BAC8`, `areas_8C1AA7A4` | 2 (2) | mars | initialisation et libération des zones ruines 1 et boss 4 (suites d'appels ; chaîne `se_boss04.mlt` du pool) |
| `TObjPlayer_8C03B8A0`, `TWindowLockOn`, `TObjColli` | 1 (1) | mars | élément borné d'un tableau ; taille `max(n, 10) * 17.0` ; rampe flottante (0.04, bornes 0 et -1) |
| `TLightEditor_8C03D4FC`, `TQuestScriptChecker_8C03D594` | 1 (1) | mars | `new C` sans parent en argument |
| `TOAirconCave02_8C1076A0` | 3 (1) | mars | libération du modèle, appel terminal sans test |
| `TBoss2DeRolLe_8C1AB0BC` | 1 (1) | mars | deux entrées de 24 octets puis un octet -1 |
| `str_ed_128al`, `str_sega_logo_e01`, `unit_8C1DDC50` | 2 (2) | mars | contrôle inline des 0x1000 mots (P5.9) puis chargement ; chaîne fusionnée (P1.7) |
| `TDebugEditFloat` (fichier `units/vt8C26D1BC.cpp`) | 26 (1) | r3ide | slot 5 de `vt8C26D1BC` : `or r11,r4` dans le délai (§9) ; le fichier passe en `r3ide`, `@unit` au nom du CSV |
| `TItemLockCountCtrl`, `unit_8C0DE788`, `unit_8C11AC98`, `unit_8C184E90`, `unit_8C244924` | 16, 7, 3, 3, 7 (1, 2, 1, 1, 1) | r3ide | blocages des phases 8 à 10 levés par le plug-in, source inchangée (§3) |
| `unit_8C1A6A4C` | 5 (2) | r3ide | `apply_corner_object(unsigned short, long)` (P2.15) |
| `TMemberCheck` | 5 (3) | r3ide | constructeur et `set_state` (plug-in) ; coches selon la distance au chef de partie écrites (`<=`, P6.5) |
| `TObjEneDubLaser` (fichier `units/vt8C273768.cpp`) | 4 (2) | r3ide | constructeur (plug-in) ; effet sur une entité : paramètre typé (P2.17), slot +0x6C à structure par valeur (P2.13) |
| `TObjEvtPlayer` (fichier `units/vt8C27FBF4.cpp`) | 11 (5) | r3ide | `TObjEvtPlayer` (ctor, dtor, run_task, qop 8C1AAAB4) et constructeur de `vt8C27FBF4` (nom de fichier en variable locale) |
| `TORevlightCave01` | 13 (6) | r3ide | `TOAirconCave01` (libération, création, rendu d'hélice) et `TORevlightCave01` (création : mouvement, `unsigned` → `float`, pas d'angle en degrés ; rendu Z/X/Y ; run_task) |
| `TOSignCave01`, `TOSignCave02`, `TOSignCave03` | 5 (3) chacune | r3ide | libération, création, rendu d'une hiérarchie à la main (fonction inline par nœud ; trois ou quatre branches) |
| `TOHangerMachine01` | 8 (2) | r3ide | création (sphère, enregistrement), rendu (bras tournés ; P2.8 : `o = o->child` avant `njPushMatrixEx`) |
| `TOComputerMachine01`, `TOCapsuleMachine01` | 6 (4), 8 (4) | r3ide | chargement (modèles Chunk des écrans dans une table), libération, création, rendu ou run_task (défilement des UV une fois par image) |
| `TItemWpnYasumuraShiki`, `TItemWpnYasuShotGun` | 6 (3) | r3ide | slots 49, 53 et 57 (tir de balles 8C175CF4, P8.7 ; `0.90000004f`, P6.2) |
| `TItemWpnYasumuraShiki2` | 8 (6) | r3ide | constructeur, slots 49, 50, 51, 53, 57 (bascules `!f`) |
| `TItemWpnCatHand` | 7 (4) | r3ide | slots 50, 51, 52, 57 |
| `TItemWpnDragonClaw` | 8 (4) | 3 | traînée `TItemEffectWeapon` (comme `TItemWpnNaganoClaw`), slots 49, 52, 53, 54 |
| `TItemWpnWindCane` | 16 (9) | r3ide | slots 39, 49, 50, 52, 53, 57, minuterie, `TItemShootWindCane` (constructeur et rendu) |
| `TItemWpnFireWand` | 11 (7) | r3ide | slots 49, 53, 54, `TItemEffFireWand` (création, constructeur, destructeur, run_task) |
| `TItemWpnBerlaCanon` | 8 (5) | 3 | deux fonctions de tir, slots 49 et 53 (P8.17), minuterie |
| `TItemWpnDorillArm` | 12 (6) | 3 | slots 49, 53, 57, minuterie, fonction de tir, rendu de la balle |
| `TItemWpnGyaranzo_8C25480C` | 1 (1) | mars | fonction de tir (modèle et particules 0x1BB) |

**Unités avancées sans être complètes** : `TItemWpnHand` (7/8), `TItemWpnThunderCane` (4/5),
`TItemWpnDevilCane` (8/12), `TItemWpnDoubleCanon` (6/7), `TWindowDuelResult` (8/10, `render` par le
plug-in), `TODoorAncient08` et `TODoorAncient09` (6/16, chargement), `TOKeyAncient03` (7/15),
`TAdOnlineFeeNotice`, `TAdOverwriteNotice`, `TAdServerRules` (menus oui/non,
`p15_menus_r3ide.cpp`), `TBoss1DragonColli_C`, `TItemEffArmor`, `TItemEffEquip` (destructeurs,
`p15_twins.cpp`).

## 3. Blocages anciens levés

Fichiers `@unit-partial` des phases 8 à 10, meilleures écritures recompilées telles quelles :

| Fonction | Écart décrit à l'époque | Résultat |
|---|---|---|
| `TItemLockCountCtrl` ctor 8C22378C | adresse de `memset` dans r1 | plug-in : MATCH |
| `unit_8C0DE788` 8C0DE7B8, 8C0DE8C4 | calculs d'adresse des écritures flottantes | plug-in : MATCH |
| `unit_8C11AC98` 8C11ACE8 | r4 = &sprite dans le délai | plug-in : MATCH |
| `unit_8C184E90` 8C184E90 | r4 dans le délai de `__construct_array` | plug-in : MATCH |
| `unit_8C244924` 8C244924 | `this + k` recalculé à chaque écriture | plug-in : MATCH |
| `TMemberCheck` 8C25BBCC, 8C25BCC8 | `this` relu dans le délai ; `extu.w` | plug-in : MATCH |
| `TWindowDuelResult::render` 8C2596C8 | `this` en dernier (§9 cas 1) | plug-in : MATCH |
| `vt8C26D1BC` slot 5 8C043438 | `or r11,r4` dans le délai | plug-in : MATCH |
| `vt8C273768` ctor 8C0F0398 | registres de la copie du vecteur | plug-in : MATCH |
| `unit_8C1A6A4C` (2) | `extu.w` dans le délai | plug-in et paramètre `unsigned short` |
| `vt8C27FBF4` ctor 8C1AAAC0 | ordre des deux derniers arguments | plug-in et nom de fichier en variable locale |

Restent bloqués avec les trois builds (sources existantes) : `PSOV2Encryption` (2), `TAdPSOPlay`
8C266354, `THeap` 8C122B3C, `TItemEffFlame` 8C1C60F8, `TItemObjMoonAtomizer` 8C259210,
`TItemObject` 8C0E7650, `TItemWpnRikoSlicer` 8C24AAB4, `TObjNewFloorWin` 8C25E710,
`TObject_8C185CE8` 8C185D94, `TSceneSora` 8C09F48C, `TWindowChallengeResult` 8C259390,
`TWindowChatSymbol` 8C1A6908, `unit_8C08233C`, `unit_8C09ED28`, `unit_8C16C328`, `unit_8C179728`,
`unit_8C184B4C` (3), `unit_8C18EFA0`, `unit_8C217F38` (cinq écritures nouvelles aussi),
`unit_8C21F8E8` (2), `vt8C26C9D0` 8C03063C.

## 4. Choix du compilateur

Fichiers de ce chantier portant `// @compiler r3ide` (26) : les cinq unités du §3 levées sans
retouche, `vt8C26D1BC`, `unit_8C1A6A4C`, `TMemberCheck`, `TWindowDuelResult`, `vt8C273768`,
`vt8C27FBF4`, les décors `TORevlightCave01`, `TOSignCave01..03`, `TOHangerMachine01`,
`TOComputerMachine01`, `TOCapsuleMachine01` (constructeur en ligne suivi d'appels, §9 cas 2), les
armes `TItemWpnYasumuraShiki`, `TItemWpnYasuShotGun`, `TItemWpnYasumuraShiki2` (écritures du vecteur
de tir), `TItemWpnCatHand` (`this` dans le délai), `TItemWpnWindCane` (appel virtuel du slot 48),
`TItemWpnFireWand` et `TItemWpnDevilCane` (événement minute u16, P2.15 ; le build du 12 mai convient
aussi à `TItemWpnDevilCane`) et `p15_menus_r3ide.cpp`
(§9 cas 7). Tout le reste est au build de mars ; les trois builds conviennent à `TItemWpnDragonClaw`,
`TItemWpnBerlaCanon`, `TItemWpnDorillArm`. Aucun fichier ne demande le build du 12 mai seul. Sans le
plug-in, ces fichiers sont `SKIPPED` (code 0, 109 fichiers en tout dans la suite).

## 5. Impasses et non tentés

- **Plan de [64](64-units-7.md) §5, non tentés faute de temps** : `TOKey*` (constructeurs de 232
  octets, `run_task` de 148), `TOMineIcon01..04` (constructeurs de 418 octets), portes `TODoor*`
  (seuls trois chargements faits), techniques à projectile `TTecFoie`/`TTecGiBarta`/`TTecMegid`/
  `TTecGiFoie`, `TBoss4Type3` (`__sinit` de 1 056 octets).
- **Impasses de [64](64-units-7.md) non rejouées** : `TORockCave*_create`, `__sinit` de
  `unit_8C10BEB8`, `icon_line_item_set_no_*`.
- **`TItemWpnScythe`** : rester en `@unit-partial` tant que `translation-units.csv` n'est pas
  régénéré (essai du Bilan).
- **Slot 49 de `TItemWpnThunderCane`** (8C24BE90, 236 octets) : copie des cibles verrouillées,
  r3/r5 permutés (ordre des déclarations, liste en fonction inline, champ typé, `-O3`, trois builds).
  La même boucle sur une liste **locale** passe dans `TItemWpnMaserBeam`.
- **Slot 49 de `TItemWpnHand`** (8C17A2FC, 140 octets) : deux `extu.b` de +0x138 et offset 0x13C
  gardé en r12 (`switch`, locale, trois builds).
- **Non écrits** : slots 52 et 57 de `TItemWpnDevilCane` et `TItemEffDevilCane` (constructeur,
  run_task) ; tir de 650 octets de `TItemWpnDoubleCanon` ; constructeurs et `run_task` des avis
  (`TAdOnlineFeeNotice`, `TAdOverwriteNotice`, `TAdServerRules`) ; `TOLightMachine01`,
  `TOCakeshopCave01`, `TOSparkMachine01` (constructeurs à calculs flottants).
- **Essais sans succès (puis résolus)** : `TObjEneDubLaser::hit` avec un `TObject *` converti
  (P2.17) ; slot 53 de `TItemWpnDevilCane` avec `x >= 0x2000` (P5.8) ; slot 53 de
  `TItemWpnBerlaCanon` avec `&=`/`|=` dans les branches (P8.17) ; rendu de `TOHangerMachine01` avec
  `o = o->child` après `njPushMatrixEx` (P2.8) ; slot 49 de `TItemWpnYasumuraShiki` avec les locaux
  dans l'ordre inverse (P8.7) ; `TItemEffDevilCane_create` rendant un pointeur ; la coche de
  `TMemberCheck` avec `>` (P6.5) ; slot 57 de `TItemWpnHand` avec `pl.vx = 1` avant les zéros.

## 6. Contradictions preuve ↔ symboles (pour l'US5 et l'agent principal)

| Adresse | Symbole | Fichier | Ce que dit la preuve |
|---|---|---|---|
| 8C03B8A0 | `TObjPlayer_get_equipped_item(TObjPlayer *this, s32)` | signatures | r4 est la base d'un tableau de pointeurs (`items[slot]`, déplacement 0) : pas un `TObjPlayer` |
| 8C1F1A1C | `TObjColli_update` | functions.csv | rampe d'un flottant (+0, pas 0.04) selon un sens (+0x18) ; rien ne la relie à `TObjColli` (unité d'une seule fonction) |
| 8C246F0C | `TItemEffDevilCane_create` | signatures | ne rend rien (`void`) : `if (parent) new TItemEffDevilCane(parent, a, b);` |
| 8C107728, 8C0FFD08, 8C0FF984, 8C0FF600, 8C0FF1E4 | `FUN_…` | functions.csv | libération du modèle de `TOAirconCave02`, `TOAirconCave01`, `TOSignCave01`, `02`, `03` (`TBinModel_release(model, 1)`, appel terminal) |
| 8C1BF870, 8C1BF5AC | `FUN_…` | functions.csv | libération de `TOComputerMachine01` (table de 4 écrans à 0) et de `TOCapsuleMachine01` |
| 8C221834, 8C1E64E4 | `FUN_…` | functions.csv | chargement des textures de l'écran de fin (`ed_512kabe_C`) et du logo SEGA (`sega_logo_e`) |
| 8C1DDC50, 8C1DDC84 | `FUN_…` | functions.csv | globale 8C4F3B40 = liste de textures 8C313D84, puis `njReleaseTexture` de cette globale |
| 8C0B5904 | `TTecMegid_create` | functions.csv | appelée par le slot 49 de `TItemWpnDevilCane` au point 5 du porteur, comme `TTecFoie_create` par `TItemWpnBearCane` : nom cohérent, mêmes arguments `(porteur, pos, angle, niveau)` |
| 8C1AA888 | `TObjEvtPlayer_ctor` | signatures | `(this, parent, entrée)` : le parent passe tel quel au constructeur de la base 8C052214 |
| 8C26D6EC | `TObjColli` | class-hierarchy | base de `TObjEvtPlayer` et `TObjEvtCollision` ; les preuves l'appellent `vt8C26D6EC` (sans nom) |
| 8C17A418 | `TItemWpnHand_start_equip_effect` | functions.csv | écrit l'échelle d'attaque +0x75C du porteur (1.05 à 1.2 selon +0x138) |

## 7. Patterns versés dans docs/45

- **P2.17** (nouveau, prouvé, `units/vt8C273768.cpp`) : paramètre pointeur typé ou converti dans le
  corps : la copie `mov r5,r14` change de place dans le prologue (mars et plug-in).
- Compléments : **P1.7** (chaînes identiques fusionnées dans le pool), **P2.8** (instruction écrite
  avant l'appel, placée dans le délai), **P2.15** (paramètre `unsigned short` d'une méthode ;
  événements minute de deux armes), **P4.4** (`if (this) new T(this, …)`), **P4.7** (liste de
  cibles membre d'une arme), **P5.8** (registre du pas), **P6.2** (`0.90000004f`, `0.46666667f`),
  **P6.5** (ordre des blocs avec `<=`), **P8.7** (trois locaux), **P8.17** (mot de drapeaux lu
  avant le test), **§9** (neuf blocages anciens levés par le plug-in sans retouche, deux avec ;
  trois écarts nouveaux), index rapide (2 lignes), Bilan recompté (115 → 119, en comptant P6.11
  et les P1.12, P1.13 des autres chantiers).

## 8. Auto-contrôle (20 tirages, graine 2026)

Tirage `random.seed(2026); random.sample(…, 20)` parmi les 149 lignes ajoutées à
`symbols/proofs.csv`, puis relecture : correspondance et relocations dans la sortie de
`mw_compare.py`, désassemblage relu pour la forme et le nom.

| Adresse | Nom | Fichier | Contrôle |
|---|---|---|---|
| 8C2476D4 | `TItemWpnDoubleCanon_on_draw_node` | units/TItemWpnDoubleCanon | MATCH, 3/3 ; slot 57 (njRotateZ) |
| 8C1BF5DC | `TOCapsuleMachine01_create` | units/TOCapsuleMachine01 | MATCH, 11/11 ; new + constructeur en ligne |
| 8C221870 | `njReleaseTexture_wrap_8C221870` | units/str_ed_128al | MATCH, 2/2 ; appel terminal |
| 8C0DE7B8 | `window_rect_info_ctor` | units/unit_8C0DE788 | MATCH ; constructeur du cadre |
| 8C2472F8 | `TItemWpnDorillArm_on_attack` | units/TItemWpnDorillArm | MATCH, 7/7 ; slot 49 |
| 8C244E34 | `TItemWpnWindCane_trigger_effect` | units/TItemWpnWindCane | MATCH, 4/4 ; slot 39 (son, slot 48) |
| 8C0F05A0 | `TObjEneDubLaser_hit_player` | units/vt8C273768 | MATCH, 3/3 ; effet sur l'entité touchée |
| 8C0FF600 | `FUN_8c0ff600` | units/TOSignCave02 | MATCH, 2/2 ; libération du modèle (nom vague, §6) |
| 8C1AAAB4 | `qop_npc_talk_kill_store_arg` | units/vt8C27FBF4 | MATCH, 1/1 ; range l'argument en 8C330898 |
| 8C043438 | `TDebugEditHex_draw_with_cursor` | units/vt8C26D1BC | MATCH, 2/2 ; slot 5 |
| 8C1AA7A4 | `area_boss04_init` | units/areas_8C1AA7A4 | MATCH, 7/7 ; banque `se_boss04.mlt` |
| 8C0FF1F8 | `TOSignCave03_create` | units/TOSignCave03 | MATCH, 7/7 |
| 8C25AD34 | `TItemWpnYasuShotGun_on_attack` | units/TItemWpnYasuShotGun | MATCH, 2/2 ; slot 49 |
| 8C1E6084 | `online_fee_notice_create_yes_no` | p15_menus_r3ide | MATCH, 7/7 ; groupe 20 |
| 8C246BEC | `TItemWpnDevilCane_start_equip_effect` | units/TItemWpnDevilCane | MATCH, 5/5 ; slot 54 |
| 8C247404 | `item_shoot_dorill_arm_create` | units/TItemWpnDorillArm | MATCH, 5/5 |
| 8C25A9D4 | `TItemWpnYasumuraShiki2` (vtable 8C289B08) | units/TItemWpnYasumuraShiki2 | 6/6 ; vtable écrite par le constructeur |
| 8C2472A0 | `TItemWpnDorillArm_on_draw_node` | units/TItemWpnDorillArm | MATCH, 3/3 ; slot 57 |
| 8C1F1A1C | `TObjColli_update` | units/TObjColli | MATCH ; nom non vérifiable (§6) |
| 8C261184 | `server_rules_notice_create_yes_no` | p15_menus_r3ide | MATCH, 7/7 ; groupe 29 |

**20/20 conformes** pour la correspondance ; 18 noms concordent avec le code, un est vague
(`FUN_8c0ff600`), un reste douteux (`TObjColli_update`) : tous deux sont décrits au §6.

## 9. Points pour l'agent principal

- **`TItemWpnScythe`** : passer `// @unit-partial TItemWpnScythe …` à `// @unit TItemWpnScythe` dans le
  même passage que la régénération de `translation-units.csv` (`tools/rebuild.sh`) : 456 unités,
  `--check` à 0 (essai du Bilan). Sans régénération, `--check` passe à 1.
- La régénération donnera 455 unités complètes (et non 453) : les fichiers `@unit` nouveaux
  coupent des segments prouvés.
- `units/vt8C26D1BC.cpp` déclare désormais `@unit TDebugEditFloat` (nom du CSV) et
  `units/vt8C27FBF4.cpp` `@unit TObjEvtPlayer`.
- `families_p14b.cpp` est gardé ; aucune famille nouvelle n'a été générée (`match_siblings.py` non
  modifié).
- Aucun téléchargement fait ni demandé.

## 10. Fichiers touchés

- `tests/mwshc/` (nouveaux) : `p15_menus_r3ide.cpp`, `p15_twins.cpp`, `units/` :
  `areas_8C032AF0`, `areas_8C08BAC8`, `areas_8C0C7B18`, `areas_8C1AA7A4`, `str_ed_128al`,
  `str_sega_logo_e01`, `unit_8C1DDC50`, `TBoss2DeRolLe_8C1AB0BC`, `TItemWpnGyaranzo_8C25480C`,
  `TItemWpnThunderCane`, `TItemWpnYasumuraShiki2`, `TLightEditor_8C03D4FC`,
  `TOAirconCave02_8C1076A0`, `TOCapsuleMachine01`, `TOComputerMachine01`, `TODoorAncient08`,
  `TODoorAncient09`, `TOHangerMachine01`, `TOKeyAncient03`, `TORevlightCave01`, `TOSignCave01`,
  `TOSignCave02`, `TOSignCave03`, `TObjColli`, `TObjEneLappy_8C05BFF0`, `TObjPlayer_8C03B8A0`,
  `TQuestScriptChecker_8C03D594`, `TWindowLockOn` (`.cpp`).
- `tests/mwshc/units/` (modifiés) : `TItemLockCountCtrl`, `TItemWpnBerlaCanon`, `TItemWpnCatHand`,
  `TItemWpnDevilCane`, `TItemWpnDorillArm`, `TItemWpnDoubleCanon`, `TItemWpnDragonClaw`,
  `TItemWpnFireWand`, `TItemWpnHand`, `TItemWpnWindCane`, `TItemWpnYasuShotGun`,
  `TItemWpnYasumuraShiki`, `TMemberCheck`, `TWindowDuelResult`, `unit_8C0DE788`, `unit_8C11AC98`,
  `unit_8C184E90`, `unit_8C1A6A4C`, `unit_8C244924`, `vt8C26D1BC`, `vt8C273768`, `vt8C27FBF4`.
- `symbols/proofs.csv` (+149 lignes), `docs/45-codegen-patterns.md`, ce document.
