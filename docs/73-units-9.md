# 73 — Unités recompilées, lot 9 (phase 16, US2)

Phase 16, chantier US2 (spec `015-signatures-units-residue`, critère SC-002). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md).

## 1. Bilan

| Mesure | Avant (phase 15) | Après | Écart |
|---|---:|---:|---:|
| Unités complètes | 455 | 493 | **+38** (objectif ≥ 30) |
| Fonctions recompilées à l'octet | 4 491 | 4 633 | +142 |
| Octets du jeu recompilés | 12,04 % | **13,15 %** (236 472 octets) | +20 094 octets (objectif ≥ 13 %) |
| Fichiers de preuve | — | 540 | +41 nouveaux, 2 modifiés |

Commandes de fin (toutes vertes) :

```text
tools/run_proofs.sh      -> rc 0 ; files: 540  as expected: 540  failed: 0
                            byte-identical functions: recompiled 4633
                            units: 1018  complete: 493  partial: 451  untouched: 74
python3 tools/match_units.py --check   -> 0
sans les builds R3 (MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x) -> 403 as expected, 137 skipped, 0 failed
```

Les 142 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unité … recompilée
(phase 16, docs/73-units-9.md, build) ; relocations vérifiées par @sym »).

## 2. Méthode

1. Liste des unités auxquelles il manque peu de fonctions (`match_units.status()`, tri par nombre
   puis octets manquants). Les unités à 1 ou 2 fonctions manquantes passent d'abord.
2. Groupes de fonctions de même forme (portes, clés, caméras) : une source écrite, puis copiée
   avec les adresses et les constantes de chaque membre.
3. Pour chaque fonction : désassemblage (`sh-elf-objdump`), lecture de l'export Ghidra
   (référence seulement), source, puis `tools/mw_compare.py` avec les trois builds (mars, `r3`,
   `r3ide`). Le premier build qui correspond est retenu (§4).
4. Écarts : variantes une par une (ordre des déclarations, macro ou inline, type d'un paramètre,
   ordre des blocs). Après une dizaine d'essais sans gain, la fonction est notée bloquée (§5).
5. Un fichier qui échoue n'est jamais laissé dans `tests/` : `match_units.py` le compterait comme
   prouvé. Le source bloqué de `TOMineIcon01` est resté hors du dépôt.

## 3. Unités ajoutées

### 3.1 Complètes (`@unit`, 38)

| Unité | Build | Fonctions nouvelles | Recette ou point notable |
|---|---|---:|---|
| `TObjNpcLappy` | r3ide | 2 | constructeur 8C15DCB8 et `select_motion` |
| `TObjRain` | r3ide | 2 | constructeur ; `init_lines` ; `y = 120.0f` |
| `TFontSmallLobby` | mars | 2 | paramètre `unsigned long rgb` (P2.18) |
| `unit_8C22C240` | mars | 2 | `if (tries < 3) {…} else break;` (P7.16) |
| `TWindowChatSymbolCtrl` | r3 | 2 | mars échoue (`extu.w`, P5.11) |
| `TPlayerSonar` | r3 | 2 | macros `MIN`/`MAX` (P3.12), `!(timer <= 90)`, `switch` 16/17 (P7.16) |
| `TCameraModeVoloptCore` | r3ide | 3 | — |
| `TCameraModeVolopt` | r3 | 2 | `d.z` avant `d.y = 0` ; joueur en local |
| `TCameraModeDebugOrbit` | r3ide | 2 | — |
| `TCameraModeDebugFree` | r3ide | 2 | `Vec3f t;` déclaré avant `def` (P8.7) |
| `TODoorAncient07` | r3ide | 6 | vtable 8C2758B0 ; `render` → `v11(400.0f, 20.0f)` |
| `TODoorAncient06`, `TODoorAncient05` | r3ide | 6 + 6 | copies de 07 (table de modèles partagée) |
| `TOKeyCol` | r3ide | 4 | `if (s != 2 && p5 < 0) s = 1; else s = 0;` ; `check_trigger` en `switch` |
| `TOKeyAncient03` | r3ide | 8 | était `@unit-partial` (chargement seul) |
| `TOKeyCave01`, `TOKeyMachine01` | r3ide | 11 + 11 | même forme que `TOKeyAncient03` |
| `TODoorCave02` | r3ide | 5 | enfant courant en local (r13) |
| `TODoorCave01` | r3ide | 7 | helpers inline dupliqués, `!(f & 1) == 1` (P5.12), `c = c->child` avant le `push` (P8.18) |
| `TODoorMachine02` | mars | 4 | méthode inline `blink(bit)` (P3.12) |
| `TEnemyKiller` | mars | 3 | premier essai |
| `unit_8C1A09E8` | mars | 3 | premier essai |
| `TObjBattery` | r3ide | 3 | — |
| `vt8C2883EC` | r3ide | 3 | — |
| `TEffStarLight2D_Base` | r3ide | 3 | `#pragma inline_depth(2)` pour le `new` du constructeur inline (P3.9) |
| `TLobbyArrow_8C03B41C` | r3ide | 2 | — |
| `TObjEneDf2Bringer_Eff_Rush` | r3ide | 2 | `is_dying` inline (`movt`) ; `else if (force <= 0.02f)` |
| `TPhotonRainbow` | r3ide | 2 | — |
| `TEF_PvrWave` | r3ide | 3 | vptr en +0x20 : premier virtuel en +8 |
| `TObjDFYutai` | mars | 3 | macro `LERP2` (P3.12) ; `if (!p \|\| !alive) return;` |
| `TObjDFDemoF` | r3ide | 3 | `long i;` avant `BinModel *m` |
| `TEffVoloptCageLaser` | r3ide | 3 | affectation en chaîne `c[0].a = c[0].a = x` (P8.18) |
| `TBoss1DragonEffBullet` | mars | 3 | calcul flottant avant l'écriture entière (P8.18) |
| `TObjRoomId` | r3ide | 3 | locaux `c1, c0, e` dans cet ordre |
| `areas_8C122B9C` | mars | 1 | premier essai |
| `subcommand_handlers_8C09EEB4` | mars | 1 | helper inline par liste ; `cmd->floor` passé directement |
| `TObjCollision` | mars | 1 | constructeur 8C0102E4 (prédicat `scale.z < 0`, `fabsf`), premier essai, trois builds |
| `TObject_8C185CE8` | mars | 1 | 8C185D94 : `new` de placement (P4.26), ancien blocage du §9 de [45](45-codegen-patterns.md) |

### 3.2 Partielles (`@unit-partial`, 5 fichiers)

| Unité | Prouvé | Bloqué |
|---|---|---|
| `TObjNpcMoja` | `render`, `select_motion` | constructeur 8C177EC0 |
| `TObjNpcBringer` | `select_motion` | constructeur 8C1781A0 |
| `TODoorMachine01` (r3ide) | 5 fonctions sur 6 | `render` 8C162400 |
| `TObjBoss2RaftSplash` | `run_task` (P4.26) | constructeur 8C185E2C |
| `TWindowEff` | constructeur 8C22B72C | `run_task`, `render` |

## 4. Choix du compilateur

- Plug-in R3 du 2 juin (`r3ide`) : 25 fichiers ; build du 12 mai (`r3`) : 3 ; mars : 15.
- Les portes et clés des niveaux Ancient, Cave, Machine passent avec le plug-in, sauf
  `TODoorMachine02` (mars).
- Les constructeurs à `this` sur la pile (P3.5) des clés : r14 réutilisé pour un paramètre avec
  mars ; le plug-in le garde comme dans l'image.

## 5. Blocages restants

| Fonction | Octets | Écart | Ce qui le lèverait |
|---|---:|---|---|
| constructeurs `TOMineIcon01` à `04` (8C13DF34…) | 4 × 418 | l'image ne réutilise jamais r14 (enregistrement mort) ; mwshc sort le 0 de la phase et prend r14. Enregistrement gardé vivant : r5/r7 permutés. Trois builds, `-O3`, une vingtaine de formes | un autre build de mwshc, ou la forme exacte de l'initialisation des phases |
| constructeurs `TObjNpcMoja` 8C177EC0, `TObjNpcBringer` 8C1781A0 | — | après le slot +0x17C : modèle en r4 puis `this` en r3 dans l'image ; l'inverse chez nous. La même source correspond pour `TObjNpcLappy` | piste : différence de classe parente ou d'ordre de champs propre à ces deux PNJ |
| `TODoorMachine01::render` 8C162400 | — | troisième panneau : `nop` dans un délai que l'image remplit | ordre des instructions du troisième appel |
| constructeur `TObjBoss2RaftSplash` 8C185E2C | — | facteur 8C291780 chargé plus tôt par mwshc | type ou portée de la globale |
| `TWindowEff::run_task` | — | l'image convertit `254.0` par `ftrc` à l'exécution ; mwshc replie en `0xFE` | une variable `volatile` ou une globale ; non essayé jusqu'au bout |
| `TWindowEff::render` | — | ordre de chargement de la demi-largeur | — |
| `__sinit` de `TBoss4Type3` | — | `tools/match_sinit.py` diverge encore | outil |

Ancien blocage levé : `TObject_8C185CE8` 8C185D94 (attribution des registres, phase 9 à 15), par le
`new` de placement (P4.26).

## 6. Contradictions entre preuves et symboles

- 8C0C6828 : `symbols/functions.csv` dit `FUN_8c0c6828` ; la preuve (`TEnemyKiller.cpp`) l'appelle
  `killed_enemies_clear` (remise à zéro d'un compteur d'ennemis tués, 26 octets). Nom non reporté
  par US2 (fichier hors périmètre).
- 8C11E8F4 : `functions.csv` dit `TODoorAncient07_update_open` ; la preuve dit `v19` (nom de slot).
  Pas de contradiction de rôle.
- Aucune autre divergence relevée dans l'échantillon (§7).

## 7. Auto-contrôle (20 fonctions, graine 2026)

Tirage `random.seed(2026); random.sample(lignes phase 16 de proofs.csv, 20)`, puis recompilation
du fichier avec son build et lecture de la ligne `mw_compare`.

| Adresse | Fonction (`functions.csv`) | Build | Résultat |
|---|---|---|---|
| 8C0C6828 | FUN_8c0c6828 | mars | MATCH |
| 8C135768 | TOKeyCave01_update_on | r3ide | MATCH |
| 8C261FB4 | player_sonar_create | r3 | MATCH |
| 8C22B72C | TWindowEff_ctor | mars | MATCH |
| 8C251970 | TEffStarLight2D_Base_create | r3ide | MATCH |
| 8C132BEC | TODoorCave01_draw_part | r3ide | MATCH |
| 8C22BA00 | TObjDFDemoF_ctor | r3ide | MATCH |
| 8C2516D4 | vt8C2883EC_run_task | r3ide | MATCH |
| 8C14F654 | TPhotonRainbow_ctor | r3ide | MATCH |
| 8C21C76C | TObjDFYutai_render | mars | MATCH |
| 8C13305C | TODoorCave01_init_lock_params | r3ide | MATCH |
| 8C136550 | TOKeyAncient03_ctor | r3ide | MATCH |
| 8C1D01C0 | TCameraModeVoloptCore_v11 | r3ide | MATCH |
| 8C177088 | TEffVoloptCageLaser_run_task | r3ide | MATCH |
| 8C1AF6F8 | TODoorMachine02_render | mars | MATCH |
| 8C251938 | TEffStarLight2D_Base_render | r3ide | MATCH |
| 8C1783D0 | TObjNpcBringer_select_motion | mars | MATCH |
| 8C1367E0 | TOKeyAncient03_render | r3ide | MATCH |
| 8C1356C8 | TOKeyCave01_run_task | r3ide | MATCH |
| 8C11E8F4 | TODoorAncient07_update_open | r3ide | MATCH |

Résultat : **20/20** à l'octet (pool compris, relocations vérifiées). Une seule remarque de nom
(8C0C6828, §6).

## 8. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : 38 unités
   passent complètes, dont `TOKeyAncient03` et `TObject_8C185CE8` (anciennement partielles).
2. Fichiers `@unit-partial` restants de ce lot : `TObjNpcMoja`, `TObjNpcBringer`,
   `TODoorMachine01`, `TObjBoss2RaftSplash`, `TWindowEff`.
3. Nom possible pour 8C0C6828 (`killed_enemies_clear`) : à confirmer par US3.
4. Aucun téléchargement fait. Aucun commit.

## 9. Fichiers touchés

- `tests/mwshc/units/` : 41 nouveaux fichiers (§3), `TOKeyAncient03.cpp` et
  `TObject_8C185CE8.cpp` modifiés.
- `symbols/proofs.csv` : 142 lignes ajoutées en fin de fichier.
- `docs/45-codegen-patterns.md` : P2.18, P3.12, P4.26, P5.12, P7.16, P8.18 ajoutés ; P8.7
  complété ; index rapide (4 lignes) ; §9 (8C185D94 résolu, 5 écarts nouveaux) ; note de bilan.
- `docs/73-units-9.md` : ce document.
